import uuid
from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator

from app.core.taxonomy import ORG_TYPES, SECTORS

Role = Literal["owner", "admin", "member"]


def _check_sectors(v: list[str]) -> list[str]:
    unknown = [s for s in v if s not in SECTORS]
    if unknown:
        raise ValueError(f"Sectores desconhecidos: {', '.join(unknown)}")
    return sorted(set(v))


def _check_org_type(v: str) -> str:
    if v not in ORG_TYPES:
        raise ValueError("Tipo de organização inválido")
    return v


class RegisterRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=10, max_length=128)
    full_name: str = Field(min_length=2, max_length=200)
    organization_name: str | None = Field(default=None, min_length=2, max_length=200)
    invitation_token: str | None = Field(default=None, max_length=128)


class LoginRequest(BaseModel):
    email: EmailStr
    password: str = Field(max_length=128)


class MembershipOut(BaseModel):
    organization_id: uuid.UUID
    organization_name: str
    role: Role


class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    email: str
    full_name: str
    is_superuser: bool


class MeOut(BaseModel):
    user: UserOut
    memberships: list[MembershipOut]


class OrganizationOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    name: str
    country: str
    org_type: str
    sectors: list[str]
    description: str
    website: str | None


class OrganizationUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=2, max_length=200)
    country: str | None = Field(default=None, pattern=r"^[A-Z]{2}$")
    org_type: str | None = None
    sectors: list[str] | None = None
    description: str | None = Field(default=None, max_length=5000)
    website: str | None = Field(default=None, max_length=500, pattern=r"^https?://")

    _sectors = field_validator("sectors")(
        lambda v: _check_sectors(v) if v is not None else v  # noqa: E731
    )
    _org_type = field_validator("org_type")(
        lambda v: _check_org_type(v) if v is not None else v  # noqa: E731
    )


class MemberOut(BaseModel):
    user_id: uuid.UUID
    email: str
    full_name: str
    role: Role
    joined_at: datetime


class MemberRoleUpdate(BaseModel):
    role: Role


class InvitationCreate(BaseModel):
    email: EmailStr
    role: Literal["admin", "member"] = "member"


class InvitationOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    email: str
    role: Role
    created_at: datetime
    expires_at: datetime


class InvitationCreatedOut(InvitationOut):
    """Returned only when an invitation is created/renewed: the token is never shown again."""

    token: str


class InvitationAccept(BaseModel):
    token: str = Field(min_length=1, max_length=128)
