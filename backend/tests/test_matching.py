from datetime import date, timedelta

from app.models import FundingOpportunity, Organization
from app.services.matching import compute_match, profile_complete

TODAY = date(2026, 12, 2)


def org(**kw: object) -> Organization:
    base = {"name": "O", "country": "MZ", "org_type": "ngo", "sectors": ["health", "education"]}
    base.update(kw)
    return Organization(**base)


def opp(**kw: object) -> FundingOpportunity:
    base = {
        "title": "T",
        "funder": "F",
        "countries": [],
        "sectors": [],
        "eligible_org_types": [],
        "deadline": None,
    }
    base.update(kw)
    return FundingOpportunity(**base)


def test_perfect_match_scores_high() -> None:
    m = compute_match(
        org(), opp(countries=["MZ"], eligible_org_types=["ngo"], sectors=["health"]), TODAY
    )
    assert m.eligible and m.score == 100


def test_wrong_country_is_ineligible() -> None:
    m = compute_match(org(), opp(countries=["AO"]), TODAY)
    assert not m.eligible and m.score <= 20


def test_wrong_org_type_is_ineligible() -> None:
    m = compute_match(org(), opp(eligible_org_types=["startup"]), TODAY)
    assert not m.eligible


def test_expired_is_ineligible_and_soon_warns() -> None:
    assert not compute_match(org(), opp(deadline=TODAY - timedelta(days=1)), TODAY).eligible
    m = compute_match(org(), opp(deadline=TODAY + timedelta(days=5)), TODAY)
    assert m.eligible and any("Prazo próximo" in w for w in m.warnings)


def test_sector_overlap_increases_score() -> None:
    none = compute_match(org(), opp(sectors=["energy"]), TODAY).score
    some = compute_match(org(), opp(sectors=["energy", "health"]), TODAY).score
    full = compute_match(org(), opp(sectors=["health"]), TODAY).score
    assert none < some < full


def test_profile_complete() -> None:
    assert profile_complete(org())
    assert not profile_complete(org(sectors=[]))
