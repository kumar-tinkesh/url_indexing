from enum import StrEnum

from sqlalchemy import JSON, ForeignKey, Index, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base, TimestampMixin


class EventLevel(StrEnum):
    SUCCESS = "success"
    INFO = "info"
    WARNING = "warning"
    ERROR = "error"
    ACTION = "action"  # something the user has to do (e.g. "Request indexing" in Search Console)


class EventKind(StrEnum):
    SITEMAP_SYNC = "sitemap_sync"  # site-level: sitemap read (or failed)
    SITEMAP_SUBMIT = "sitemap_submit"  # site-level: sitemap re-submitted to Search Console
    DISCOVERED = "discovered"  # new URL found in the sitemap
    UPDATED = "updated"  # URL's <lastmod> changed
    SUBMITTED = "submitted"  # sent to an engine (ok or failed)
    SKIPPED = "skipped"  # not sent (no credits, not verified, ...)
    INDEX_CHECK = "index_check"  # index status checked
    REQUEST_INDEXING = "request_indexing"  # reminder: click "Request indexing" in Search Console


class UrlEvent(TimestampMixin, Base):
    """One line in a URL's (or a site's) timeline. Written by workers, read by the portal."""

    __tablename__ = "url_events"
    __table_args__ = (
        Index("ix_url_events_user_id_id", "user_id", "id"),
        Index("ix_url_events_user_id_url", "user_id", "url"),
        Index("ix_url_events_site_id_id", "site_id", "id"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"))
    site_id: Mapped[int | None] = mapped_column(ForeignKey("sites.id", ondelete="SET NULL"))
    url: Mapped[str | None] = mapped_column(Text)  # None = site-level event
    url_item_id: Mapped[int | None] = mapped_column(ForeignKey("url_items.id", ondelete="SET NULL"))

    kind: Mapped[str] = mapped_column(String(40))
    level: Mapped[str] = mapped_column(String(10))
    message: Mapped[str] = mapped_column(String(500))
    # Proof / next step: a link the user can click (live page, Search Console, Bing, ...)
    ref_url: Mapped[str | None] = mapped_column(Text)
    ref_label: Mapped[str | None] = mapped_column(String(80))
    data: Mapped[dict | None] = mapped_column(JSON)  # raw details (status codes, engine, ...)
