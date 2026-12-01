from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class PageCheckIn(BaseModel):
    url: str = Field(min_length=1, max_length=2048)


class AiStatus(BaseModel):
    enabled: bool  # LLM configured; if False, checks are rule-based and free
    provider: str | None
    cost_per_check: int
    allowed: bool  # user has the ai_tools permission
    cache_hours: int


class Issue(BaseModel):
    severity: str
    title: str
    evidence: str
    fix: str


class Analysis(BaseModel):
    verdict: str
    summary: str
    issues: list[Issue]
    next_steps: list[str]


class PageAuditOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    url: str
    url_item_id: int | None
    facts: dict
    google: dict | None
    analysis: Analysis
    source: str
    credits_charged: int
    created_at: datetime
    cached: bool = False  # True if an earlier result was reused (no charge)
