from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field, computed_field

from app.integrations.indexnow import key_file_url


class SiteCreateIn(BaseModel):
    domain: str = Field(min_length=1, max_length=300, examples=["example.com"])


class SiteOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    domain: str
    created_at: datetime

    google_sa_email: str | None
    google_property: str | None
    google_verified: bool
    google_verified_at: datetime | None
    google_checked_at: datetime | None
    google_error: str | None

    indexnow_key: str | None
    indexnow_verified: bool
    indexnow_verified_at: datetime | None
    indexnow_checked_at: datetime | None
    indexnow_error: str | None

    @computed_field
    @property
    def indexnow_key_url(self) -> str | None:
        return key_file_url(self.domain, self.indexnow_key) if self.indexnow_key else None


class SitemapSubmitIn(BaseModel):
    url: str = Field(min_length=1, max_length=2048, examples=["https://example.com/sitemap.xml"])


class SitemapOut(BaseModel):
    """Subset of Search Console's sitemap resource."""

    path: str
    last_submitted: str | None = None
    last_downloaded: str | None = None
    is_pending: bool = False
    is_index: bool = False
    warnings: int = 0
    errors: int = 0
    urls_submitted: int | None = None
