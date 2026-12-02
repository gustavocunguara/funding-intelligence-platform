import uuid
from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict, Field

from app.schemas.identity import Role


class OverviewOut(BaseModel):
    users: int
    active_users: int
    superusers: int
    organizations: int
    organizations_with_complete_profile: int
    opportunities: int
    open_opportunities: int
    trackings: int
    pipeline_by_status: dict[str, int]
    signups_last_7_days: int
    signups_last_30_days: int
    active_users_last_7_days: int
    ai_analyses_this_month: int
    ai_tokens_this_month: int


class AdminMembership(BaseModel):
    organization_id: uuid.UUID
    organization_name: str
    role: Role


class AdminUserOut(BaseModel):
    id: uuid.UUID
    email: str
    full_name: str
    is_active: bool
    is_superuser: bool
    created_at: datetime
    last_login_at: datetime | None
    memberships: list[AdminMembership]


class AdminUserPage(BaseModel):
    total: int
    items: list[AdminUserOut]


class AdminUserUpdate(BaseModel):
    is_active: bool | None = None
    is_superuser: bool | None = None


class AdminPasswordSet(BaseModel):
    password: str = Field(min_length=10, max_length=128)


class AdminOrgOut(BaseModel):
    id: uuid.UUID
    name: str
    country: str
    org_type: str
    sectors: list[str]
    profile_complete: bool
    member_count: int
    tracking_count: int
    ai_analyses_this_month: int
    created_at: datetime


class AdminOrgPage(BaseModel):
    total: int
    items: list[AdminOrgOut]


class AdminOrgMember(BaseModel):
    user_id: uuid.UUID
    email: str
    full_name: str
    role: Role
    is_active: bool


class AdminOrgDetail(AdminOrgOut):
    description: str
    website: str | None
    members: list[AdminOrgMember]
    pending_invitations: int
    pipeline_by_status: dict[str, int]


class AuditEventOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    created_at: datetime
    actor_email: str
    action: str
    target_type: str
    target_id: str | None
    summary: str
    details: dict[str, Any]
