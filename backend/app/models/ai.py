import uuid
from typing import Any

from sqlalchemy import JSON, ForeignKey, Integer, String, UniqueConstraint, Uuid
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base
from app.models.mixins import IdMixin, TenantMixin, TimestampMixin


class AIAnalysis(IdMixin, TimestampMixin, TenantMixin, Base):
    """Latest AI fit analysis of an opportunity for one organization (tenant data)."""

    __tablename__ = "ai_analyses"
    __table_args__ = (UniqueConstraint("organization_id", "opportunity_id"),)

    opportunity_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("funding_opportunities.id", ondelete="CASCADE"), index=True
    )
    result: Mapped[dict[str, Any]] = mapped_column(JSON)
    model: Mapped[str] = mapped_column(String(100))
    created_by_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid, ForeignKey("users.id", ondelete="SET NULL")
    )


class AIUsageEvent(IdMixin, TimestampMixin, TenantMixin, Base):
    """One billable AI call; used for per-organization monthly quotas and cost tracking."""

    __tablename__ = "ai_usage_events"

    kind: Mapped[str] = mapped_column(String(50))
    model: Mapped[str] = mapped_column(String(100))
    input_tokens: Mapped[int] = mapped_column(Integer, default=0)
    output_tokens: Mapped[int] = mapped_column(Integer, default=0)
    user_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid, ForeignKey("users.id", ondelete="SET NULL")
    )
