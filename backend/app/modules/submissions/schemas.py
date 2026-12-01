from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field

from app.modules.submissions.models import Engine

MAX_URLS_PER_REQUEST = 10_000  # hard cap; each user also has max_batch_size


class SubmissionCreateIn(BaseModel):
    engine: Engine
    urls: list[str] = Field(min_length=1, max_length=MAX_URLS_PER_REQUEST)


class RejectedUrl(BaseModel):
    url: str
    reason: str


class SubmissionOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    engine: str
    status: str
    site_id: int | None
    total_urls: int
    submitted_count: int
    failed_count: int
    indexed_count: int
    credits_used: int
    credits_refunded: int
    created_at: datetime
    updated_at: datetime


class UrlItemOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    url: str
    submit_status: str
    submit_error: str | None
    submitted_at: datetime | None
    index_status: str
    index_source: str | None
    index_detail: str | None
    last_crawl_at: datetime | None
    last_checked_at: datetime | None
    next_check_at: datetime | None
    check_count: int


class SubmissionDetailOut(SubmissionOut):
    urls: list[UrlItemOut]
    # How URLs are checked: "gsc" (Search Console, exact), "serper" (Google search),
    # "mixed", or None (no checker available -> paused)
    index_checker: str | None = None


class SubmissionCreateOut(BaseModel):
    submission: SubmissionOut
    rejected: list[RejectedUrl]


class EngineInfo(BaseModel):
    name: str
    label: str
    cost_per_url: int
    allowed: bool


class StatsOut(BaseModel):
    total_urls: int
    submitted: int
    failed: int
    indexed: int


class IndexCheckStatus(BaseModel):
    serper_enabled: bool  # SERP API key configured (checks for sites not verified for Google)
    allowed: bool  # this user has the index_check permission
    days: list[int]


class RecheckOut(BaseModel):
    queued: int
