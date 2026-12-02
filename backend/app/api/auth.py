from datetime import UTC, datetime

from fastapi import APIRouter, HTTPException, Request, Response, status

from app.api.deps import CurrentUser, DbSession
from app.core.config import get_settings
from app.core.rate_limit import login_limiter
from app.core.security import (
    SESSION_COOKIE,
    create_access_token,
    hash_password,
    verify_password,
)
from app.models import User
from app.schemas.identity import LoginRequest, MembershipOut, MeOut, RegisterRequest, UserOut
from app.services.identity import (
    accept_pending_invitations,
    create_organization,
    get_user_by_email,
    normalize_email,
)

router = APIRouter(prefix="/api/auth", tags=["auth"])


def _set_session_cookie(response: Response, user: User) -> None:
    settings = get_settings()
    response.set_cookie(
        SESSION_COOKIE,
        create_access_token(user.id),
        max_age=settings.access_token_ttl_minutes * 60,
        httponly=True,
        secure=settings.cookie_secure,
        samesite="lax",
        path="/",
    )


def _me(user: User) -> MeOut:
    return MeOut(
        user=UserOut.model_validate(user),
        memberships=[
            MembershipOut(
                organization_id=m.organization_id,
                organization_name=m.organization.name,
                role=m.role,
            )
            for m in sorted(user.memberships, key=lambda m: m.organization.name.lower())
        ],
    )


@router.post("/register", response_model=MeOut, status_code=status.HTTP_201_CREATED)
def register(payload: RegisterRequest, response: Response, db: DbSession) -> MeOut:
    email = normalize_email(str(payload.email))
    if get_user_by_email(db, email):
        raise HTTPException(status.HTTP_409_CONFLICT, "Já existe uma conta com este email")
    user = User(
        email=email,
        password_hash=hash_password(payload.password),
        full_name=payload.full_name.strip(),
    )
    db.add(user)
    db.flush()
    joined = accept_pending_invitations(db, user)
    if payload.organization_name:
        create_organization(db, user, payload.organization_name)
    elif joined == 0:
        db.rollback()
        raise HTTPException(
            status.HTTP_422_UNPROCESSABLE_CONTENT,
            "Indique o nome da organização (não existe nenhum convite para este email)",
        )
    db.commit()
    db.refresh(user)
    _set_session_cookie(response, user)
    return _me(user)


@router.post("/login", response_model=MeOut)
def login(payload: LoginRequest, request: Request, response: Response, db: DbSession) -> MeOut:
    settings = get_settings()
    email = normalize_email(str(payload.email))
    client_ip = request.client.host if request.client else "unknown"
    if not login_limiter.hit(
        f"{client_ip}:{email}", settings.login_max_attempts, settings.login_window_seconds
    ):
        raise HTTPException(
            status.HTTP_429_TOO_MANY_REQUESTS, "Demasiadas tentativas. Tente mais tarde."
        )
    user = get_user_by_email(db, email)
    if (
        user is None
        or not user.is_active
        or not verify_password(payload.password, user.password_hash)
    ):
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Email ou palavra-passe incorrectos")
    accept_pending_invitations(db, user)
    user.last_login_at = datetime.now(UTC)
    db.commit()
    db.refresh(user)
    _set_session_cookie(response, user)
    return _me(user)


@router.post("/logout", status_code=status.HTTP_204_NO_CONTENT)
def logout(response: Response) -> None:
    response.delete_cookie(SESSION_COOKIE, path="/")


@router.get("/me", response_model=MeOut)
def me(user: CurrentUser) -> MeOut:
    return _me(user)
