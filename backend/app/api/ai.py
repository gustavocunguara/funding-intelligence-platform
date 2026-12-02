import uuid
from datetime import UTC, datetime
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import func, select

from app.api.deps import DbSession, Tenant, TenantContext
from app.core.config import get_settings
from app.models import AIAnalysis, AIUsageEvent, FundingOpportunity
from app.schemas.ai import AIUsageOut, AnalysisOut, FitAnalysis
from app.services.ai_gateway import (
    AINotConfiguredError,
    AIProvider,
    AIRefusedError,
    AIUnavailableError,
    get_ai_provider,
)

router = APIRouter(prefix="/api", tags=["ai"])
Provider = Annotated[AIProvider | None, Depends(get_ai_provider)]


def _usage_this_month(db: DbSession, tenant: TenantContext) -> int:
    start = datetime.now(UTC).replace(day=1, hour=0, minute=0, second=0, microsecond=0)
    return (
        db.scalar(
            select(func.count())
            .select_from(AIUsageEvent)
            .where(AIUsageEvent.organization_id == tenant.org_id, AIUsageEvent.created_at >= start)
        )
        or 0
    )


@router.get("/ai/usage", response_model=AIUsageOut)
def ai_usage(tenant: Tenant, db: DbSession, provider: Provider) -> AIUsageOut:
    return AIUsageOut(
        enabled=provider is not None,
        used_this_month=_usage_this_month(db, tenant),
        monthly_limit=get_settings().ai_monthly_request_limit,
    )


def _get_analysis(db: DbSession, tenant: TenantContext, opp_id: uuid.UUID) -> AIAnalysis | None:
    return db.scalar(
        select(AIAnalysis).where(
            AIAnalysis.organization_id == tenant.org_id, AIAnalysis.opportunity_id == opp_id
        )
    )


def _out(a: AIAnalysis) -> AnalysisOut:
    return AnalysisOut(
        analysis=FitAnalysis.model_validate(a.result), model=a.model, created_at=a.updated_at
    )


@router.get("/opportunities/{opportunity_id}/analysis", response_model=AnalysisOut)
def get_analysis(opportunity_id: uuid.UUID, tenant: Tenant, db: DbSession) -> AnalysisOut:
    a = _get_analysis(db, tenant, opportunity_id)
    if a is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Ainda não existe análise")
    return _out(a)


@router.post("/opportunities/{opportunity_id}/analysis", response_model=AnalysisOut)
def run_analysis(
    opportunity_id: uuid.UUID, tenant: Tenant, db: DbSession, provider: Provider
) -> AnalysisOut:
    if provider is None:
        raise HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE, "Análise por IA não configurada")
    opp = db.get(FundingOpportunity, opportunity_id)
    if opp is None or not opp.is_published:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Oportunidade não encontrada")
    if _usage_this_month(db, tenant) >= get_settings().ai_monthly_request_limit:
        raise HTTPException(
            status.HTTP_429_TOO_MANY_REQUESTS, "Limite mensal de análises de IA atingido"
        )
    try:
        result = provider.analyze_fit(tenant.organization, opp)
    except AINotConfiguredError as exc:
        raise HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE, str(exc)) from exc
    except AIRefusedError as exc:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, str(exc)) from exc
    except AIUnavailableError as exc:
        raise HTTPException(status.HTTP_502_BAD_GATEWAY, str(exc)) from exc

    db.add(
        AIUsageEvent(
            organization_id=tenant.org_id,
            kind="fit_analysis",
            model=result.model,
            input_tokens=result.input_tokens,
            output_tokens=result.output_tokens,
            user_id=tenant.user.id,
        )
    )
    a = _get_analysis(db, tenant, opp.id)
    if a is None:
        a = AIAnalysis(organization_id=tenant.org_id, opportunity_id=opp.id)
        db.add(a)
    a.result = result.analysis.model_dump()
    a.model = result.model
    a.created_by_id = tenant.user.id
    db.commit()
    db.refresh(a)
    return _out(a)
