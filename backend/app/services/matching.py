"""Rule-based matching between an organization profile and a funding opportunity.

Transparent by design: every point in the score comes with a human-readable reason, so
users understand *why* something was recommended (and AI analysis can build on top).
"""

from dataclasses import dataclass, field
from datetime import date, timedelta

from app.core.taxonomy import ORG_TYPES, SECTORS
from app.models import FundingOpportunity, Organization


@dataclass
class Match:
    score: int = 0
    eligible: bool = True
    reasons: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)


def compute_match(org: Organization, opp: FundingOpportunity, today: date | None = None) -> Match:
    today = today or date.today()
    m = Match()

    # Geography (30)
    if not opp.countries:
        m.score += 25
        m.reasons.append("Aberto a organizações de qualquer país")
    elif org.country in opp.countries:
        m.score += 30
        m.reasons.append(f"Elegível para organizações de {org.country}")
    else:
        m.eligible = False
        m.warnings.append(f"Restrito a: {', '.join(opp.countries)}")

    # Organization type (20)
    if not opp.eligible_org_types:
        m.score += 15
        m.reasons.append("Sem restrição de tipo de organização")
    elif org.org_type in opp.eligible_org_types:
        m.score += 20
        m.reasons.append(f"Aceita {ORG_TYPES.get(org.org_type, org.org_type)}")
    else:
        m.eligible = False
        allowed = ", ".join(ORG_TYPES.get(t, t) for t in opp.eligible_org_types)
        m.warnings.append(f"Destinado a: {allowed}")

    # Sector fit (50)
    if not opp.sectors:
        m.score += 20
        m.reasons.append("Sem sector específico")
    else:
        overlap = sorted(set(org.sectors or []) & set(opp.sectors))
        if overlap:
            m.score += 25 + round(25 * len(overlap) / len(opp.sectors))
            m.reasons.append("Sectores em comum: " + ", ".join(SECTORS[s] for s in overlap))
        else:
            m.warnings.append("Nenhum sector em comum com o perfil da organização")

    # Deadline
    if opp.deadline is not None:
        if opp.deadline < today:
            m.eligible = False
            m.warnings.append("Prazo expirado")
        elif opp.deadline <= today + timedelta(days=14):
            m.warnings.append(f"Prazo próximo: {opp.deadline.isoformat()}")

    if not m.eligible:
        m.score = min(m.score, 20)
    m.score = max(0, min(100, m.score))
    return m


def profile_complete(org: Organization) -> bool:
    return bool(org.country and org.org_type and org.org_type != "other" and org.sectors)
