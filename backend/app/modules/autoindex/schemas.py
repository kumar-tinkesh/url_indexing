from datetime import datetime

from pydantic import BaseModel, Field


class AutoIndexIn(BaseModel):
    enabled: bool
    sitemap_url: str | None = Field(default=None, max_length=2048)
    indexnow: bool = True  # submit new / changed URLs to Bing & Yandex
    gsc_sitemap: bool = True  # re-submit the sitemap to Google Search Console on changes
    skip_existing: bool = False  # first sync: record existing URLs without submitting them


class AutoIndexOut(BaseModel):
    enabled: bool
    sitemap_url: str
    indexnow: bool
    gsc_sitemap: bool
    skip_existing: bool
    hook_url: str | None  # POST here after each deploy (Netlify / Vercel / GitHub Actions)
    sync_every_hours: int
    last_synced_at: datetime | None
    last_sync_error: str | None
    last_sync_found: int | None
    last_sync_new: int | None
    tracked: int
    in_sitemap: int
    pending: int
    submitted: int
    # Why some steps won't run (shown as hints in the UI)
    indexnow_ready: bool
    google_ready: bool


class TrackedUrlOut(BaseModel):
    url: str
    lastmod: str | None
    first_seen_at: datetime
    in_sitemap: bool
    pending_submit: bool
    last_submitted_at: datetime | None
    index_status: str
    index_detail: str | None


class SyncQueuedOut(BaseModel):
    queued: bool
    message: str
