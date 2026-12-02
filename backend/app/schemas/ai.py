from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field


class FitAnalysis(BaseModel):
    """Structured output requested from the model (also the API response body)."""

    fit_level: Literal["alta", "media", "baixa"]
    summary: str = Field(description="2-4 frases: porque esta oportunidade serve ou não serve")
    strengths: list[str] = Field(description="Pontos fortes da organização para esta candidatura")
    gaps: list[str] = Field(description="Lacunas ou riscos de elegibilidade a resolver")
    next_steps: list[str] = Field(description="Passos concretos para preparar a candidatura")
    questions_to_verify: list[str] = Field(
        description="Dúvidas de elegibilidade a confirmar no edital ou com o financiador"
    )


class AnalysisOut(BaseModel):
    analysis: FitAnalysis
    model: str
    created_at: datetime


class AIUsageOut(BaseModel):
    enabled: bool
    used_this_month: int
    monthly_limit: int
