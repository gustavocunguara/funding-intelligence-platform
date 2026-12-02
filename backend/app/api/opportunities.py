import uuid
from datetime import date, timedelta
from typing import Literal

from fastapi import APIRouter, HTTPException, Query, status
from sqlalchemy import or_, select

from app.api.deps import DbSession, Tenant, TenantContext
from app.models import FundingOpportunity, OpportunityTracking
from app.schemas.funding import (
    DashboardOut,
    MatchOut,
    OpportunityOut,
    OpportunityPage,
    OpportunityWithMatch,
    PipelineItem,
    TrackingIn,
    TrackingOut,
)
from app.services.matching import compute_match, profile_complete

router = APIRouter(prefix="/api", tags=["opportunities"])


def _open_opportunities(db: DbSession) -> list[FundingOpportunity]:
    today = date.today()
    return list(
        db.scalars(
            select(FundingOpportunity).where(
                FundingOpportunity.is_published.is_(True),
                or_(FundingOpportunity.deadline.is_(None), FundingOpportunity.deadline >= today),
            )
        ).all()
    )


def _trackings(db: DbSession, tenant: TenantContext) -> dict[uuid.UUID, OpportunityTracking]:
    rows = db.scalars(
        select(OpportunityTracking).where(OpportunityTracking.organization_id == tenant.org_id)
    ).all()
    return {t.opportunity_id: t for t in rows}


def _with_match(
    tenant: TenantContext, opp: FundingOpportunity, tracking: OpportunityTracking | None
) -> OpportunityWithMatch:
    m = compute_match(tenant.organization, opp)
    return OpportunityWithMatch(
        opportunity=OpportunityOut.model_validate(opp),
        match=MatchOut(score=m.score, eligible=m.eligible, reasons=m.reasons, warnings=m.warnings),
        tracking=TrackingOut.model_validate(tracking) if tracking else None,
    )


@router.get("/opportunities", response_model=OpportunityPage)
def list_opportunities(
    tenant: Tenant,
    db: DbSession,
    q: str | None = Query(default=None, max_length=200),
    sector: str | None = None,
    funding_type: str | None = None,
    eligible_only: bool = True,
    sort: Literal["score", "deadline"] = "score",
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
) -> OpportunityPage:
    tracks = _trackings(db, tenant)
    items = [_with_match(tenant, o, tracks.get(o.id)) for o in _open_opportunities(db)]
    if q:
        needle = q.lower()
        items = [
            i
            for i in items
            if needle
            in f"{i.opportunity.title} {i.opportunity.funder} {i.opportunity.summary}".lower()
        ]
    if sector:
        items = [i for i in items if sector in i.opportunity.sectors]
    if funding_type:
        items = [i for i in items if i.opportunity.funding_type == funding_type]
    if eligible_only:
        items = [i for i in items if i.match.eligible]
    far = date.max
    if sort == "score":
        items.sort(key=lambda i: (-i.match.score, i.opportunity.deadline or far))
    else:
        items.sort(key=lambda i: (i.opportunity.deadline or far, -i.match.score))
    return OpportunityPage(total=len(items), items=items[offset : offset + limit])


def _get_opportunity(db: DbSession, opportunity_id: uuid.UUID) -> FundingOpportunity:
    opp = db.get(FundingOpportunity, opportunity_id)
    if opp is None or not opp.is_published:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Oportunidade não encontrada")
    return opp


def _get_tracking(
    db: DbSession, tenant: TenantContext, opportunity_id: uuid.UUID
) -> OpportunityTracking | None:
    return db.scalar(
        select(OpportunityTracking).where(
            OpportunityTracking.organization_id == tenant.org_id,
            OpportunityTracking.opportunity_id == opportunity_id,
        )
    )


@router.get("/opportunities/{opportunity_id}", response_model=OpportunityWithMatch)
def get_opportunity(
    opportunity_id: uuid.UUID, tenant: Tenant, db: DbSession
) -> OpportunityWithMatch:
    opp = _get_opportunity(db, opportunity_id)
    return _with_match(tenant, opp, _get_tracking(db, tenant, opp.id))


@router.put("/opportunities/{opportunity_id}/tracking", response_model=TrackingOut)
def upsert_tracking(
    opportunity_id: uuid.UUID, payload: TrackingIn, tenant: Tenant, db: DbSession
) -> TrackingOut:
    opp = _get_opportunity(db, opportunity_id)
    tracking = _get_tracking(db, tenant, opp.id)
    if tracking is None:
        tracking = OpportunityTracking(organization_id=tenant.org_id, opportunity_id=opp.id)
        db.add(tracking)
    tracking.status = payload.status
    tracking.notes = payload.notes
    tracking.updated_by_id = tenant.user.id
    db.commit()
    db.refresh(tracking)
    return TrackingOut.model_validate(tracking)


@router.delete("/opportunities/{opportunity_id}/tracking", status_code=status.HTTP_204_NO_CONTENT)
def delete_tracking(opportunity_id: uuid.UUID, tenant: Tenant, db: DbSession) -> None:
    tracking = _get_tracking(db, tenant, opportunity_id)
    if tracking is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Não está no pipeline")
    db.delete(tracking)
    db.commit()


@router.get("/pipeline", response_model=list[PipelineItem])
def pipeline(tenant: Tenant, db: DbSession) -> list[PipelineItem]:
    rows = db.scalars(
        select(OpportunityTracking)
        .where(OpportunityTracking.organization_id == tenant.org_id)
        .order_by(OpportunityTracking.updated_at.desc())
    ).all()
    return [
        PipelineItem(
            opportunity=OpportunityOut.model_validate(t.opportunity),
            tracking=TrackingOut.model_validate(t),
        )
        for t in rows
    ]


@router.get("/dashboard", response_model=DashboardOut)
def dashboard(tenant: Tenant, db: DbSession) -> DashboardOut:
    tracks = _trackings(db, tenant)
    items = [_with_match(tenant, o, tracks.get(o.id)) for o in _open_opportunities(db)]
    eligible = [i for i in items if i.match.eligible]
    soon_limit = date.today() + timedelta(days=30)
    closing = sorted(
        (i for i in eligible if i.opportunity.deadline and i.opportunity.deadline <= soon_limit),
        key=lambda i: i.opportunity.deadline or date.max,
    )
    top = sorted(eligible, key=lambda i: -i.match.score)
    counts: dict[str, int] = {}
    for t in tracks.values():
        counts[t.status] = counts.get(t.status, 0) + 1
    return DashboardOut(
        profile_complete=profile_complete(tenant.organization),
        open_opportunities=len(items),
        eligible_opportunities=len(eligible),
        closing_soon=closing[:5],
        top_matches=top[:5],
        pipeline_counts=counts,
    )
