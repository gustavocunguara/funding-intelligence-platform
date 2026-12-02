"""Import every model here so Alembic autogenerate and metadata.create_all see them."""

from app.models.ai import AIAnalysis, AIUsageEvent
from app.models.funding import FundingOpportunity, OpportunityTracking
from app.models.identity import Invitation, Membership, Organization, User

__all__ = [
    "AIAnalysis",
    "AIUsageEvent",
    "FundingOpportunity",
    "Invitation",
    "Membership",
    "OpportunityTracking",
    "Organization",
    "User",
]
