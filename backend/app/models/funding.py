import uuid
from datetime import date

from sqlalchemy import (
    JSON,
    BigInteger,
    Boolean,
    Date,
    ForeignKey,
    String,
    Text,
    UniqueConstraint,
    Uuid,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base
from app.models.mixins import IdMixin, TenantMixin, TimestampMixin

TRACKING_STATUSES = ("interested", "preparing", "submitted", "won", "lost", "discarded")


class FundingOpportunity(IdMixin, TimestampMixin, Base):
    """Global catalog (public information, curated by platform admins) — NOT tenant data."""

    __tablename__ = "funding_opportunities"

    title: Mapped[str] = mapped_column(String(300))
    funder: Mapped[str] = mapped_column(String(200))
    summary: Mapped[str] = mapped_column(String(1000), default="")
    description: Mapped[str] = mapped_column(Text, default="")
    url: Mapped[str | None] = mapped_column(String(1000))
    funding_type: Mapped[str] = mapped_column(String(32), default="grant")
    # Empty list = no restriction.
    countries: Mapped[list[str]] = mapped_column(JSON, default=list)
    sectors: Mapped[list[str]] = mapped_column(JSON, default=list)
    eligible_org_types: Mapped[list[str]] = mapped_column(JSON, default=list)
    amount_min: Mapped[int | None] = mapped_column(BigInteger)
    amount_max: Mapped[int | None] = mapped_column(BigInteger)
    currency: Mapped[str] = mapped_column(String(3), default="USD")
    deadline: Mapped[date | None] = mapped_column(Date, index=True)  # None = rolling/open
    is_published: Mapped[bool] = mapped_column(Boolean, default=True, index=True)
    source: Mapped[str | None] = mapped_column(String(200))
    created_by_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid, ForeignKey("users.id", ondelete="SET NULL")
    )


class OpportunityTracking(IdMixin, TimestampMixin, TenantMixin, Base):
    """An organization's pipeline entry for one opportunity (tenant data)."""

    __tablename__ = "opportunity_trackings"
    __table_args__ = (UniqueConstraint("organization_id", "opportunity_id"),)

    opportunity_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("funding_opportunities.id", ondelete="CASCADE"), index=True
    )
    status: Mapped[str] = mapped_column(String(16), default="interested")
    notes: Mapped[str] = mapped_column(Text, default="")
    updated_by_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid, ForeignKey("users.id", ondelete="SET NULL")
    )

    opportunity: Mapped[FundingOpportunity] = relationship()
