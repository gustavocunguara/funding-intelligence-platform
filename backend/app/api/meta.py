from fastapi import APIRouter

from app.core.taxonomy import FUNDING_TYPES, ORG_TYPES, SECTORS

router = APIRouter(prefix="/api", tags=["meta"])


@router.get("/taxonomy")
def taxonomy() -> dict[str, dict[str, str]]:
    return {"sectors": SECTORS, "org_types": ORG_TYPES, "funding_types": FUNDING_TYPES}
