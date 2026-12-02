"""Platform administration (superusers only): opportunity catalog and basic stats."""

import uuid

from fastapi import APIRouter, HTTPException, UploadFile, status
from pydantic import ValidationError
from sqlalchemy import func, select

from app.api.deps import DbSession, Superuser
from app.models import FundingOpportunity, OpportunityTracking, Organization, User
from app.schemas.funding import (
    ImportResult,
    OpportunityCreate,
    OpportunityOut,
    OpportunityUpdate,
)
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
    db.commit()
    return OpportunityOut.model_validate(opp)


def _get(db: DbSession, opportunity_id: uuid.UUID) -> FundingOpportunity:
    opp = db.get(FundingOpportunity, opportunity_id)
    if opp is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Oportunidade não encontrada")
    return opp


@router.patch("/opportunities/{opportunity_id}", response_model=OpportunityOut)
def update(
    opportunity_id: uuid.UUID, payload: OpportunityUpdate, _: Superuser, db: DbSession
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
    for field, value in validated.model_dump().items():
        setattr(opp, field, value)
    db.commit()
    db.refresh(opp)
    return OpportunityOut.model_validate(opp)


@router.delete("/opportunities/{opportunity_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete(opportunity_id: uuid.UUID, _: Superuser, db: DbSession) -> None:
    db.delete(_get(db, opportunity_id))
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
    return ImportResult(created=created, errors=errors)
