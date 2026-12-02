"""Platform administration (superusers only).

Superusers manage the global opportunity catalog and oversee users and organizations. This is
the only place where data of several tenants is read together; every endpoint depends on
`Superuser`, and every change is written to the audit log in the same transaction.
"""

import uuid
from datetime import UTC, date, datetime, timedelta

from fastapi import APIRouter, HTTPException, Query, UploadFile, status
from pydantic import ValidationError
from sqlalchemy import func, or_, select

from app.api.deps import DbSession, Superuser
from app.core.security import hash_password
from app.models import (
    AdminAuditEvent,
    AIUsageEvent,
    FundingOpportunity,
    Invitation,
    Membership,
    OpportunityTracking,
    Organization,
    User,
)
from app.schemas.admin import (
    AdminMembership,
    AdminOrgDetail,
    AdminOrgMember,
    AdminOrgOut,
    AdminOrgPage,
    AdminPasswordSet,
    AdminUserOut,
    AdminUserPage,
    AdminUserUpdate,
    AuditEventOut,
    OverviewOut,
)
from app.schemas.funding import (
    ImportResult,
    OpportunityCreate,
    OpportunityOut,
    OpportunityUpdate,
)
from app.services import audit
from app.services.matching import profile_complete
from app.services.opportunity_import import CSV_COLUMNS, import_csv

router = APIRouter(prefix="/api/admin", tags=["admin"])
MAX_UPLOAD_BYTES = 5 * 1024 * 1024


@router.get("/stats")
def stats(_: Superuser, db: DbSession) -> dict[str, int]:
    def count(model: type) -> int:
        return db.scalar(select(func.count()).select_from(model)) or 0

    return {
        "users": count(User),
        "organizations": count(Organization),
        "opportunities": count(FundingOpportunity),
        "trackings": count(OpportunityTracking),
    }


@router.get("/opportunities", response_model=list[OpportunityOut])
def list_all(_: Superuser, db: DbSession) -> list[OpportunityOut]:
    rows = db.scalars(
        select(FundingOpportunity).order_by(FundingOpportunity.created_at.desc())
    ).all()
    return [OpportunityOut.model_validate(o) for o in rows]


@router.post("/opportunities", response_model=OpportunityOut, status_code=status.HTTP_201_CREATED)
def create(payload: OpportunityCreate, user: Superuser, db: DbSession) -> OpportunityOut:
    opp = FundingOpportunity(**payload.model_dump(), created_by_id=user.id)
    db.add(opp)
    db.flush()
    audit.record(db, user, "opportunity.create", "opportunity", opp.id, f"Criou «{opp.title}»")
    db.commit()
    return OpportunityOut.model_validate(opp)


def _get(db: DbSession, opportunity_id: uuid.UUID) -> FundingOpportunity:
    opp = db.get(FundingOpportunity, opportunity_id)
    if opp is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Oportunidade não encontrada")
    return opp


@router.patch("/opportunities/{opportunity_id}", response_model=OpportunityOut)
def update(
    opportunity_id: uuid.UUID, payload: OpportunityUpdate, user: Superuser, db: DbSession
) -> OpportunityOut:
    opp = _get(db, opportunity_id)
    merged = OpportunityOut.model_validate(opp).model_dump() | payload.model_dump(
        exclude_unset=True
    )
    try:
        validated = OpportunityCreate.model_validate(merged)
    except ValidationError as exc:
        msgs = [f"{'.'.join(map(str, e['loc'])) or 'dados'}: {e['msg']}" for e in exc.errors()]
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, "; ".join(msgs)) from exc
    changed = sorted(payload.model_dump(exclude_unset=True))
    for field, value in validated.model_dump().items():
        setattr(opp, field, value)
    audit.record(
        db,
        user,
        "opportunity.update",
        "opportunity",
        opp.id,
        f"Editou «{opp.title}»",
        fields=changed,
    )
    db.commit()
    db.refresh(opp)
    return OpportunityOut.model_validate(opp)


@router.delete("/opportunities/{opportunity_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete(opportunity_id: uuid.UUID, user: Superuser, db: DbSession) -> None:
    opp = _get(db, opportunity_id)
    audit.record(db, user, "opportunity.delete", "opportunity", opp.id, f"Apagou «{opp.title}»")
    db.delete(opp)
    db.commit()


@router.get("/opportunities-import/template", response_model=dict[str, str])
def import_template(_: Superuser) -> dict[str, str]:
    return {"columns": CSV_COLUMNS, "list_separator": ";"}


@router.post("/opportunities-import", response_model=ImportResult)
async def import_opportunities(file: UploadFile, user: Superuser, db: DbSession) -> ImportResult:
    content = await file.read(MAX_UPLOAD_BYTES + 1)
    if len(content) > MAX_UPLOAD_BYTES:
        raise HTTPException(status.HTTP_413_CONTENT_TOO_LARGE, "Ficheiro maior que 5 MB")
    try:
        created, errors = import_csv(db, content, user.id)
    except UnicodeDecodeError as exc:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "O CSV deve estar em UTF-8") from exc
    audit.record(
        db,
        user,
        "opportunity.import",
        "opportunity",
        None,
        f"Importou {created} oportunidade(s) de {file.filename or 'CSV'}",
        created=created,
        errors=len(errors),
    )
    db.commit()
    return ImportResult(created=created, errors=errors)


# --- Overview -------------------------------------------------------------------------------


def _month_start() -> datetime:
    return datetime.now(UTC).replace(day=1, hour=0, minute=0, second=0, microsecond=0)


@router.get("/overview", response_model=OverviewOut)
def overview(_: Superuser, db: DbSession) -> OverviewOut:
    def count(stmt: object) -> int:
        return db.scalar(stmt) or 0  # type: ignore[call-overload]

    now = datetime.now(UTC)
    today = date.today()
    orgs = db.scalars(select(Organization)).all()
    pipeline = dict(
        db.execute(
            select(OpportunityTracking.status, func.count()).group_by(OpportunityTracking.status)
        ).all()
    )
    month = _month_start()
    return OverviewOut(
        users=count(select(func.count()).select_from(User)),
        active_users=count(select(func.count()).select_from(User).where(User.is_active.is_(True))),
        superusers=count(select(func.count()).select_from(User).where(User.is_superuser.is_(True))),
        organizations=len(orgs),
        organizations_with_complete_profile=sum(profile_complete(o) for o in orgs),
        opportunities=count(select(func.count()).select_from(FundingOpportunity)),
        open_opportunities=count(
            select(func.count())
            .select_from(FundingOpportunity)
            .where(
                FundingOpportunity.is_published.is_(True),
                or_(FundingOpportunity.deadline.is_(None), FundingOpportunity.deadline >= today),
            )
        ),
        trackings=sum(pipeline.values()),
        pipeline_by_status={str(k): int(v) for k, v in pipeline.items()},
        signups_last_7_days=count(
            select(func.count()).select_from(User).where(User.created_at >= now - timedelta(7))
        ),
        signups_last_30_days=count(
            select(func.count()).select_from(User).where(User.created_at >= now - timedelta(30))
        ),
        active_users_last_7_days=count(
            select(func.count()).select_from(User).where(User.last_login_at >= now - timedelta(7))
        ),
        ai_analyses_this_month=count(
            select(func.count()).select_from(AIUsageEvent).where(AIUsageEvent.created_at >= month)
        ),
        ai_tokens_this_month=count(
            select(
                func.coalesce(func.sum(AIUsageEvent.input_tokens + AIUsageEvent.output_tokens), 0)
            ).where(AIUsageEvent.created_at >= month)
        ),
    )


# --- Users ----------------------------------------------------------------------------------


def _user_out(u: User) -> AdminUserOut:
    return AdminUserOut(
        id=u.id,
        email=u.email,
        full_name=u.full_name,
        is_active=u.is_active,
        is_superuser=u.is_superuser,
        created_at=u.created_at,
        last_login_at=u.last_login_at,
        memberships=[
            AdminMembership(
                organization_id=m.organization_id,
                organization_name=m.organization.name,
                role=m.role,
            )
            for m in sorted(u.memberships, key=lambda m: m.organization.name.lower())
        ],
    )


@router.get("/users", response_model=AdminUserPage)
def list_users(
    _: Superuser,
    db: DbSession,
    q: str | None = Query(default=None, max_length=200),
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
) -> AdminUserPage:
    where = []
    if q:
        like = f"%{q.strip().lower()}%"
        where.append(or_(func.lower(User.email).like(like), func.lower(User.full_name).like(like)))
    total = db.scalar(select(func.count()).select_from(User).where(*where)) or 0
    users = db.scalars(
        select(User).where(*where).order_by(User.created_at.desc()).limit(limit).offset(offset)
    ).all()
    return AdminUserPage(total=total, items=[_user_out(u) for u in users])


def _get_user(db: DbSession, user_id: uuid.UUID) -> User:
    u = db.get(User, user_id)
    if u is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Utilizador não encontrado")
    return u


def _active_superusers(db: DbSession) -> int:
    return (
        db.scalar(
            select(func.count())
            .select_from(User)
            .where(User.is_superuser.is_(True), User.is_active.is_(True))
        )
        or 0
    )


@router.patch("/users/{user_id}", response_model=AdminUserOut)
def update_user(
    user_id: uuid.UUID, payload: AdminUserUpdate, actor: Superuser, db: DbSession
) -> AdminUserOut:
    u = _get_user(db, user_id)
    if u.id == actor.id:
        raise HTTPException(
            status.HTTP_409_CONFLICT, "Não pode alterar o estado ou as permissões da própria conta"
        )
    removes_superuser = (
        u.is_superuser
        and u.is_active
        and (payload.is_superuser is False or payload.is_active is False)
    )
    if removes_superuser and _active_superusers(db) <= 1:
        raise HTTPException(
            status.HTTP_409_CONFLICT, "Tem de existir pelo menos um superadministrador activo"
        )
    changes: list[str] = []
    if payload.is_active is not None and payload.is_active != u.is_active:
        u.is_active = payload.is_active
        changes.append("activou a conta" if payload.is_active else "desactivou a conta")
    if payload.is_superuser is not None and payload.is_superuser != u.is_superuser:
        u.is_superuser = payload.is_superuser
        changes.append(
            "deu acesso de superadministrador"
            if payload.is_superuser
            else "retirou acesso de superadministrador"
        )
    if changes:
        audit.record(
            db,
            actor,
            "user.update",
            "user",
            u.id,
            f"{u.email}: {', '.join(changes)}",
            is_active=u.is_active,
            is_superuser=u.is_superuser,
        )
        db.commit()
        db.refresh(u)
    return _user_out(u)


@router.post("/users/{user_id}/password", status_code=status.HTTP_204_NO_CONTENT)
def set_user_password(
    user_id: uuid.UUID, payload: AdminPasswordSet, actor: Superuser, db: DbSession
) -> None:
    u = _get_user(db, user_id)
    u.password_hash = hash_password(payload.password)
    audit.record(db, actor, "user.password_reset", "user", u.id, f"{u.email}: nova palavra-passe")
    db.commit()


# --- Organizations --------------------------------------------------------------------------


def _org_counts(
    db: DbSession, org_ids: list[uuid.UUID]
) -> tuple[dict[uuid.UUID, int], dict[uuid.UUID, int], dict[uuid.UUID, int]]:
    def grouped(column: object, *where: object) -> dict[uuid.UUID, int]:
        rows = db.execute(
            select(column, func.count())  # type: ignore[call-overload]
            .where(column.in_(org_ids), *where)  # type: ignore[attr-defined]
            .group_by(column)
        ).all()
        return {k: int(v) for k, v in rows}

    return (
        grouped(Membership.organization_id),
        grouped(OpportunityTracking.organization_id),
        grouped(AIUsageEvent.organization_id, AIUsageEvent.created_at >= _month_start()),
    )


def _org_out(o: Organization, members: int, trackings: int, ai: int) -> AdminOrgOut:
    return AdminOrgOut(
        id=o.id,
        name=o.name,
        country=o.country,
        org_type=o.org_type,
        sectors=o.sectors or [],
        profile_complete=profile_complete(o),
        member_count=members,
        tracking_count=trackings,
        ai_analyses_this_month=ai,
        created_at=o.created_at,
    )


@router.get("/organizations", response_model=AdminOrgPage)
def list_organizations(
    _: Superuser,
    db: DbSession,
    q: str | None = Query(default=None, max_length=200),
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
) -> AdminOrgPage:
    where = [func.lower(Organization.name).like(f"%{q.strip().lower()}%")] if q else []
    total = db.scalar(select(func.count()).select_from(Organization).where(*where)) or 0
    orgs = db.scalars(
        select(Organization)
        .where(*where)
        .order_by(Organization.created_at.desc())
        .limit(limit)
        .offset(offset)
    ).all()
    members, trackings, ai = _org_counts(db, [o.id for o in orgs])
    return AdminOrgPage(
        total=total,
        items=[
            _org_out(o, members.get(o.id, 0), trackings.get(o.id, 0), ai.get(o.id, 0)) for o in orgs
        ],
    )


@router.get("/organizations/{organization_id}", response_model=AdminOrgDetail)
def get_organization(organization_id: uuid.UUID, _: Superuser, db: DbSession) -> AdminOrgDetail:
    o = db.get(Organization, organization_id)
    if o is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Organização não encontrada")
    members, trackings, ai = _org_counts(db, [o.id])
    rows = db.execute(
        select(Membership, User)
        .join(User, User.id == Membership.user_id)
        .where(Membership.organization_id == o.id)
        .order_by(User.full_name)
    ).all()
    pipeline = dict(
        db.execute(
            select(OpportunityTracking.status, func.count())
            .where(OpportunityTracking.organization_id == o.id)
            .group_by(OpportunityTracking.status)
        ).all()
    )
    base = _org_out(o, members.get(o.id, 0), trackings.get(o.id, 0), ai.get(o.id, 0))
    return AdminOrgDetail(
        **base.model_dump(),
        description=o.description,
        website=o.website,
        members=[
            AdminOrgMember(
                user_id=u.id,
                email=u.email,
                full_name=u.full_name,
                role=m.role,
                is_active=u.is_active,
            )
            for m, u in rows
        ],
        pending_invitations=db.scalar(
            select(func.count()).select_from(Invitation).where(Invitation.organization_id == o.id)
        )
        or 0,
        pipeline_by_status={str(k): int(v) for k, v in pipeline.items()},
    )


# --- Audit log ------------------------------------------------------------------------------


@router.get("/audit", response_model=list[AuditEventOut])
def audit_log(
    _: Superuser,
    db: DbSession,
    limit: int = Query(default=100, ge=1, le=500),
) -> list[AuditEventOut]:
    rows = db.scalars(
        select(AdminAuditEvent).order_by(AdminAuditEvent.created_at.desc()).limit(limit)
    ).all()
    return [AuditEventOut.model_validate(r) for r in rows]
