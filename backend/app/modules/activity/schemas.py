from datetime import datetime

from pydantic import BaseModel, ConfigDict


class EventOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    site_id: int | None
    url: str | None
    url_item_id: int | None
    kind: str
    level: str
    message: str
    ref_url: str | None
    ref_label: str | None
    data: dict | None
    created_at: datetime


class EventPage(BaseModel):
    items: list[EventOut]
    total: int
    next_before_id: int | None  # pass as before_id for older events; None = no more


class UrlSubmissionOut(BaseModel):
    """This URL inside one submission (one engine)."""

    url_item_id: int
    submission_id: int
    engine: str
    submit_status: str
    submit_error: str | None
    submitted_at: datetime | None
    index_status: str
    index_detail: str | None
    last_checked_at: datetime | None
    next_check_at: datetime | None


class TrackedOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    lastmod: str | None
    first_seen_at: datetime
    last_seen_at: datetime
    in_sitemap: bool
    pending_submit: bool
    last_submitted_at: datetime | None


class UrlLinks(BaseModel):
    page: str
    gsc_inspect: str
    google_search: str
    bing_search: str


class UrlDetailOut(BaseModel):
    url: str
    site_id: int | None
    site_domain: str | None
    index_status: str  # best known: indexed / not_indexed / unknown
    tracked: TrackedOut | None
    submissions: list[UrlSubmissionOut]
    links: UrlLinks
    events: list[EventOut]  # oldest first (timeline order)
