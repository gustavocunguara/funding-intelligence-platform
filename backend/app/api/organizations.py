import uuid

from fastapi import APIRouter, HTTPException, status
from sqlalchemy import func, select

from app.api.deps import ROLE_RANK, CurrentUser, DbSession, Tenant, TenantAdmin
from app.models import Invitation, Membership, User
from app.schemas.identity import (
    InvitationCreate,
    InvitationCreatedOut,
    InvitationOut,
    MemberOut,
    MemberRoleUpdate,
    MembershipOut,
    OrganizationOut,
    OrganizationUpdate,
)
from app.services.identity import (
    create_organization,
    get_user_by_email,
    issue_invitation_token,
    normalize_email,
)

router = APIRouter(prefix="/api/organizations", tags=["organizations"])


@router.post("", response_model=MembershipOut, status_code=status.HTTP_201_CREATED)
def create_org(payload: OrganizationUpdate, user: CurrentUser, db: DbSession) -> MembershipOut:
    if not payload.name:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, "Nome obrigatório")
    org = create_organization(db, user, payload.name)
    db.commit()
    return MembershipOut(organization_id=org.id, organization_name=org.name, role="owner")


@router.get("/current", response_model=OrganizationOut)
def get_current_org(tenant: Tenant) -> OrganizationOut:
    return OrganizationOut.model_validate(tenant.organization)


@router.patch("/current", response_model=OrganizationOut)
def update_current_org(
    payload: OrganizationUpdate, tenant: TenantAdmin, db: DbSession
) -> OrganizationOut:
    org = tenant.organization
    nullable = {"website"}
    for field, value in payload.model_dump(exclude_unset=True).items():
        if value is not None or field in nullable:
            setattr(org, field, value)
    db.commit()
    db.refresh(org)
    return OrganizationOut.model_validate(org)


@router.get("/current/members", response_model=list[MemberOut])
def list_members(tenant: Tenant, db: DbSession) -> list[MemberOut]:
    rows = db.execute(
        select(Membership, User)
        .join(User, User.id == Membership.user_id)
        .where(Membership.organization_id == tenant.org_id)
        .order_by(User.full_name)
    ).all()
    return [
        MemberOut(
            user_id=u.id, email=u.email, full_name=u.full_name, role=m.role, joined_at=m.created_at
        )
        for m, u in rows
    ]


def _get_member(db: DbSession, tenant_org: uuid.UUID, user_id: uuid.UUID) -> Membership:
    m = db.scalar(
        select(Membership).where(
            Membership.organization_id == tenant_org, Membership.user_id == user_id
        )
    )
    if m is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Membro não encontrado")
    return m


def _owner_count(db: DbSession, org_id: uuid.UUID) -> int:
    return (
        db.scalar(
            select(func.count())
            .select_from(Membership)
            .where(Membership.organization_id == org_id, Membership.role == "owner")
        )
        or 0
    )


@router.patch("/current/members/{user_id}", response_model=MemberOut)
def update_member_role(
    user_id: uuid.UUID, payload: MemberRoleUpdate, tenant: TenantAdmin, db: DbSession
) -> MemberOut:
    m = _get_member(db, tenant.org_id, user_id)
    # Admins cannot grant or modify ownership; only owners can.
    if "owner" in (payload.role, m.role) and tenant.role != "owner":
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Apenas o dono pode alterar donos")
    if m.role == "owner" and payload.role != "owner" and _owner_count(db, tenant.org_id) <= 1:
        raise HTTPException(status.HTTP_409_CONFLICT, "A organização precisa de pelo menos um dono")
    m.role = payload.role
    db.commit()
    return MemberOut(
        user_id=m.user_id,
        email=m.user.email,
        full_name=m.user.full_name,
        role=m.role,
        joined_at=m.created_at,
    )


@router.delete("/current/members/{user_id}", status_code=status.HTTP_204_NO_CONTENT)
def remove_member(user_id: uuid.UUID, tenant: Tenant, db: DbSession) -> None:
    m = _get_member(db, tenant.org_id, user_id)
    is_self = user_id == tenant.user.id
    if not is_self and (not tenant.has_role("admin") or ROLE_RANK[m.role] > ROLE_RANK[tenant.role]):
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Permissões insuficientes")
    if m.role == "owner" and _owner_count(db, tenant.org_id) <= 1:
        raise HTTPException(status.HTTP_409_CONFLICT, "A organização precisa de pelo menos um dono")
    db.delete(m)
    db.commit()


@router.get("/current/invitations", response_model=list[InvitationOut])
def list_invitations(tenant: TenantAdmin, db: DbSession) -> list[InvitationOut]:
    invites = db.scalars(
        select(Invitation)
        .where(Invitation.organization_id == tenant.org_id)
        .order_by(Invitation.created_at.desc())
    ).all()
    return [InvitationOut.model_validate(i) for i in invites]


@router.post(
    "/current/invitations",
    response_model=InvitationCreatedOut,
    status_code=status.HTTP_201_CREATED,
)
def create_invitation(
    payload: InvitationCreate, tenant: TenantAdmin, db: DbSession
) -> InvitationCreatedOut:
    """Create an invitation, or renew it (new link + expiry) if one exists for this email."""
    email = normalize_email(str(payload.email))
    existing_user = get_user_by_email(db, email)
    if existing_user and db.scalar(
        select(Membership).where(
            Membership.organization_id == tenant.org_id, Membership.user_id == existing_user.id
        )
    ):
        raise HTTPException(status.HTTP_409_CONFLICT, "Este utilizador já é membro")
    inv = db.scalar(
        select(Invitation).where(
            Invitation.organization_id == tenant.org_id, Invitation.email == email
        )
    )
    if inv is None:
        inv = Invitation(organization_id=tenant.org_id, email=email)
        db.add(inv)
    inv.role = payload.role
    inv.invited_by_id = tenant.user.id
    token = issue_invitation_token(inv)
    db.commit()
    return InvitationCreatedOut.model_validate(
        {**InvitationOut.model_validate(inv).model_dump(), "token": token}
    )


@router.delete("/current/invitations/{invitation_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_invitation(invitation_id: uuid.UUID, tenant: TenantAdmin, db: DbSession) -> None:
    inv = db.scalar(
        select(Invitation).where(
            Invitation.id == invitation_id, Invitation.organization_id == tenant.org_id
        )
    )
    if inv is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Convite não encontrado")
    db.delete(inv)
    db.commit()
