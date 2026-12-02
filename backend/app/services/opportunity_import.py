"""CSV import for the opportunity catalog. Lists inside a cell are separated by ';'."""

import csv
import io
import uuid
from typing import Any

from pydantic import ValidationError
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import FundingOpportunity
from app.schemas.funding import OpportunityCreate

LIST_FIELDS = ("countries", "sectors", "eligible_org_types")
CSV_COLUMNS = (
    "title,funder,summary,description,url,funding_type,countries,sectors,"
    "eligible_org_types,amount_min,amount_max,currency,deadline,source"
)
MAX_ROWS = 2000


def import_csv(db: Session, content: bytes, created_by: uuid.UUID | None) -> tuple[int, list[str]]:
    text = content.decode("utf-8-sig")
    reader = csv.DictReader(io.StringIO(text))
    created, errors = 0, []
    existing = {
        (t.lower(), f.lower())
        for t, f in db.execute(select(FundingOpportunity.title, FundingOpportunity.funder)).all()
    }
    for line_no, row in enumerate(reader, start=2):
        if line_no - 1 > MAX_ROWS:
            errors.append(f"Limite de {MAX_ROWS} linhas atingido; restantes ignoradas")
            break
        data: dict[str, Any] = {k.strip(): (v or "").strip() for k, v in row.items() if k}
        for f in LIST_FIELDS:
            data[f] = [x.strip() for x in data.get(f, "").split(";") if x.strip()]
        for f in ("amount_min", "amount_max", "deadline", "url", "source"):
            if data.get(f) == "":
                data[f] = None
        for f in ("funding_type", "currency"):
            if not data.get(f):
                data.pop(f, None)
        try:
            opp = OpportunityCreate.model_validate(data)
        except ValidationError as exc:
            first = exc.errors()[0]
            errors.append(f"Linha {line_no}: {'.'.join(map(str, first['loc']))} — {first['msg']}")
            continue
        key = (opp.title.lower(), opp.funder.lower())
        if key in existing:
            errors.append(f"Linha {line_no}: já existe ({opp.title} — {opp.funder}); ignorada")
            continue
        existing.add(key)
        db.add(FundingOpportunity(**opp.model_dump(), created_by_id=created_by))
        created += 1
    db.commit()
    return created, errors
