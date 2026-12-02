import uuid
from datetime import date, datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from app.core.taxonomy import FUNDING_TYPES, ORG_TYPES, SECTORS

TrackingStatus = Literal["interested", "preparing", "submitted", "won", "lost", "discarded"]


def _validate_list(values: list[str], allowed: dict[str, str], label: str) -> list[str]:
    bad = [v for v in values if v not in allowed]
    if bad:
        raise ValueError(f"{label} desconhecidos: {', '.join(bad)}")
    return sorted(set(values))


class OpportunityBase(BaseModel):
    title: str = Field(min_length=3, max_length=300)
    funder: str = Field(min_length=2, max_length=200)
    summary: str = Field(default="", max_length=1000)
    description: str = Field(default="", max_length=20000)
    url: str | None = Field(default=None, max_length=1000, pattern=r"^https?://")
    funding_type: str = "grant"
    countries: list[str] = Field(default_factory=list)
    sectors: list[str] = Field(default_factory=list)
    eligible_org_types: list[str] = Field(default_factory=list)
    amount_min: int | None = Field(default=None, ge=0)
    amount_max: int | None = Field(default=None, ge=0)
    currency: str = Field(default="USD", pattern=r"^[A-Z]{3}$")
    deadline: date | None = None
    is_published: bool = True
    source: str | None = Field(default=None, max_length=200)

    @field_validator("funding_type")
    @classmethod
    def _ft(cls, v: str) -> str:
        if v not in FUNDING_TYPES:
            raise ValueError("Tipo de financiamento inválido")
        return v

    @field_validator("countries")
    @classmethod
    def _countries(cls, v: list[str]) -> list[str]:
        v = [c.strip().upper() for c in v if c.strip()]
        if any(len(c) != 2 or not c.isalpha() for c in v):
            raise ValueError("Países devem ser códigos ISO de 2 letras (ex.: MZ)")
        return sorted(set(v))

    @field_validator("sectors")
    @classmethod
    def _sectors(cls, v: list[str]) -> list[str]:
        return _validate_list(v, SECTORS, "Sectores")

    @field_validator("eligible_org_types")
    @classmethod
    def _types(cls, v: list[str]) -> list[str]:
        return _validate_list(v, ORG_TYPES, "Tipos de organização")

    @model_validator(mode="after")
    def _amounts(self) -> "OpportunityBase":
        if self.amount_min and self.amount_max and self.amount_min > self.amount_max:
            raise ValueError("amount_min não pode ser maior que amount_max")
        return self


class OpportunityCreate(OpportunityBase):
    pass


class OpportunityUpdate(BaseModel):
    """Partial update: validated by merging into the existing record via OpportunityBase."""

    model_config = ConfigDict(extra="forbid")

    title: str | None = None
    funder: str | None = None
    summary: str | None = None
    description: str | None = None
    url: str | None = None
    funding_type: str | None = None
    countries: list[str] | None = None
    sectors: list[str] | None = None
    eligible_org_types: list[str] | None = None
    amount_min: int | None = None
    amount_max: int | None = None
    currency: str | None = None
    deadline: date | None = None
    is_published: bool | None = None
    source: str | None = None


class OpportunityOut(OpportunityBase):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    created_at: datetime


class MatchOut(BaseModel):
    score: int
    eligible: bool
    reasons: list[str]
    warnings: list[str]


class TrackingIn(BaseModel):
    status: TrackingStatus = "interested"
    notes: str = Field(default="", max_length=10000)


class TrackingOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    status: TrackingStatus
    notes: str
    updated_at: datetime


class OpportunityWithMatch(BaseModel):
    opportunity: OpportunityOut
    match: MatchOut
    tracking: TrackingOut | None = None


class OpportunityPage(BaseModel):
    total: int
    items: list[OpportunityWithMatch]


class PipelineItem(BaseModel):
    opportunity: OpportunityOut
    tracking: TrackingOut


class DashboardOut(BaseModel):
    profile_complete: bool
    open_opportunities: int
    eligible_opportunities: int
    closing_soon: list[OpportunityWithMatch]
    top_matches: list[OpportunityWithMatch]
    pipeline_counts: dict[str, int]


class ImportResult(BaseModel):
    created: int
    errors: list[str]
