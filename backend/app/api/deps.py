"""Request dependencies: authenticated user and tenant (organization) context.

Tenant isolation rule: every endpoint touching tenant data depends on `get_tenant`, which
resolves the organization from the `X-Organization-Id` header AND verifies membership of
the authenticated user. Services receive `TenantContext` and must filter by `org_id`.
"""

import uuid
from collections.abc import Callable
from dataclasses import dataclass
from typing import Annotated

from fastapi import Cookie, Depends, Header, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.security import SESSION_COOKIE, decode_access_token
from app.db.session import get_db
from app.models import Membership, Organization, User

DbSession = Annotated[Session, Depends(get_db)]

ROLE_RANK = {"member": 0, "admin": 1, "owner": 2}


def get_current_user(
    db: DbSession,
    session_token: Annotated[str | None, Cookie(alias=SESSION_COOKIE)] = None,
) -> User:
    user_id = decode_access_token(session_token) if session_token else None
    user = db.get(User, user_id) if user_id else None
    if user is None or not user.is_active:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Sessão inválida ou expirada")
    return user


CurrentUser = Annotated[User, Depends(get_current_user)]


def require_superuser(user: CurrentUser) -> User:
    if not user.is_superuser:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Apenas administradores da plataforma")
    return user


Superuser = Annotated[User, Depends(require_superuser)]


@dataclass(frozen=True)
class TenantContext:
    org_id: uuid.UUID
    organization: Organization
    user: User
    role: str

    def has_role(self, minimum: str) -> bool:
        return ROLE_RANK[self.role] >= ROLE_RANK[minimum]


def get_tenant(
    db: DbSession,
    user: CurrentUser,
    x_organization_id: Annotated[uuid.UUID | None, Header()] = None,
) -> TenantContext:
    if x_organization_id is None:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Cabeçalho X-Organization-Id em falta")
    membership = db.scalar(
        select(Membership).where(
            Membership.organization_id == x_organization_id, Membership.user_id == user.id
        )
    )
    # 404 (not 403) so non-members cannot probe which organization ids exist.
    if membership is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Organização não encontrada")
    return TenantContext(
        org_id=membership.organization_id,
        organization=membership.organization,
        user=user,
        role=membership.role,
    )


Tenant = Annotated[TenantContext, Depends(get_tenant)]


def require_role(minimum: str) -> Callable[[TenantContext], TenantContext]:
    def checker(tenant: Tenant) -> TenantContext:
        if not tenant.has_role(minimum):
            raise HTTPException(status.HTTP_403_FORBIDDEN, "Permissões insuficientes")
        return tenant

    return checker


TenantAdmin = Annotated[TenantContext, Depends(require_role("admin"))]
