from datetime import UTC, datetime

from fastapi import APIRouter, HTTPException, Request, Response, status

from app.api.deps import CurrentUser, DbSession
from app.core.config import get_settings
from app.core.rate_limit import login_limiter
from app.core.security import (
    SESSION_COOKIE,
    create_access_token,
    hash_password,
    verify_dummy_password,
    verify_password,
)
from app.models import User
from app.schemas.identity import (
    InvitationAccept,
    LoginRequest,
    MembershipOut,
    MeOut,
    RegisterRequest,
    UserOut,
)
from app.services.identity import (
    accept_invitation,
    create_organization,
    get_user_by_email,
    normalize_email,
)

router = APIRouter(prefix="/api/auth", tags=["auth"])

INVALID_INVITATION = (
    "Convite inválido ou expirado. Confirme que usa o email para onde foi enviado o convite "
    "ou peça um novo link."
)


def _client_ip(request: Request) -> str:
    return request.client.host if request.client else "unknown"


def _too_many() -> HTTPException:
    return HTTPException(
        status.HTTP_429_TOO_MANY_REQUESTS, "Demasiadas tentativas. Tente mais tarde."
    )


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
def register(
    payload: RegisterRequest, request: Request, response: Response, db: DbSession
) -> MeOut:
    settings = get_settings()
    if not login_limiter.hit(
        f"register:{_client_ip(request)}",
        settings.register_max_per_ip,
        settings.register_window_seconds,
    ):
        raise _too_many()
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
    if payload.invitation_token:
        if accept_invitation(db, user, payload.invitation_token) is None:
            db.rollback()
            raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, INVALID_INVITATION)
    elif payload.organization_name:
        create_organization(db, user, payload.organization_name)
    else:
        db.rollback()
        raise HTTPException(
            status.HTTP_422_UNPROCESSABLE_CONTENT,
            "Indique o nome da organização ou use o link de convite que recebeu",
        )
    db.commit()
    db.refresh(user)
    _set_session_cookie(response, user)
    return _me(user)


@router.post("/login", response_model=MeOut)
def login(payload: LoginRequest, request: Request, response: Response, db: DbSession) -> MeOut:
    settings = get_settings()
    email = normalize_email(str(payload.email))
    client_ip = _client_ip(request)
    window = settings.login_window_seconds
    # Per account+IP (guessing one password) and per IP (spraying many accounts).
    if not login_limiter.hit(
        f"login:{client_ip}:{email}", settings.login_max_attempts, window
    ) or not login_limiter.hit(f"login-ip:{client_ip}", settings.login_max_per_ip, window):
        raise _too_many()
    user = get_user_by_email(db, email)
    if user is None:
        verify_dummy_password(payload.password)  # same cost: do not reveal unknown emails
    if (
        user is None
        or not user.is_active
        or not verify_password(payload.password, user.password_hash)
    ):
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Email ou palavra-passe incorrectos")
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


@router.post("/accept-invitation", response_model=MeOut)
def accept_invitation_endpoint(
    payload: InvitationAccept, user: CurrentUser, db: DbSession
) -> MeOut:
    """Signed-in users (existing accounts) join an organization through an invitation link."""
    if accept_invitation(db, user, payload.token) is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, INVALID_INVITATION)
    db.commit()
    db.refresh(user)
    return _me(user)
