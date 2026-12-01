from datetime import datetime
from enum import StrEnum
from typing import Optional

from sqlalchemy import DateTime, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, TimestampMixin


class Engine(StrEnum):
    GOOGLE = "google"
    INDEXNOW = "indexnow"


class SubmissionStatus(StrEnum):
    QUEUED = "queued"
    PROCESSING = "processing"
    DONE = "done"  # at least one URL submitted
    FAILED = "failed"  # nothing submitted


class SubmitStatus(StrEnum):
    PENDING = "pending"
    SUBMITTED = "submitted"
    FAILED = "failed"


class IndexStatus(StrEnum):
    UNKNOWN = "unknown"
    INDEXED = "indexed"
    NOT_INDEXED = "not_indexed"


class Submission(TimestampMixin, Base):
    """One batch of URLs submitted together."""

    __tablename__ = "submissions"

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    # Set when every URL belongs to one site (most batches); null for mixed batches.
    site_id: Mapped[int | None] = mapped_column(ForeignKey("sites.id", ondelete="SET NULL"))
    engine: Mapped[str] = mapped_column(String(20))
    status: Mapped[str] = mapped_column(String(20), default=SubmissionStatus.QUEUED)
    total_urls: Mapped[int] = mapped_column(Integer, default=0)
    submitted_count: Mapped[int] = mapped_column(Integer, default=0)
    failed_count: Mapped[int] = mapped_column(Integer, default=0)
    indexed_count: Mapped[int] = mapped_column(Integer, default=0)
    credits_used: Mapped[int] = mapped_column(Integer, default=0)  # charged up front
    credits_refunded: Mapped[int] = mapped_column(Integer, default=0)  # returned for failed URLs
    # When the "all index checks done" email was sent (None = not yet)
    notified_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    urls: Mapped[list["UrlItem"]] = relationship(
        back_populates="submission", cascade="all, delete-orphan", order_by="UrlItem.id"
    )


class UrlItem(TimestampMixin, Base):
    """One URL inside a submission + its submit / index status."""

    __tablename__ = "url_items"

    id: Mapped[int] = mapped_column(primary_key=True)
    submission_id: Mapped[int] = mapped_column(
        ForeignKey("submissions.id", ondelete="CASCADE"), index=True
    )
    site_id: Mapped[int | None] = mapped_column(ForeignKey("sites.id", ondelete="SET NULL"))
    url: Mapped[str] = mapped_column(Text)

    submit_status: Mapped[str] = mapped_column(String(20), default=SubmitStatus.PENDING)
    submit_error: Mapped[str | None] = mapped_column(Text)
    submitted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    index_status: Mapped[str] = mapped_column(String(20), default=IndexStatus.UNKNOWN)
    index_source: Mapped[str | None] = mapped_column(String(20))  # which checker: "gsc", "serper"
    index_detail: Mapped[str | None] = mapped_column(String(200))  # e.g. "Crawled - currently not indexed"
    last_crawl_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))  # from Google
    last_checked_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    next_check_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), index=True)
    check_count: Mapped[int] = mapped_column(Integer, default=0)

    submission: Mapped[Submission] = relationship(back_populates="urls")
    site: Mapped[Optional["Site"]] = relationship()  # noqa: F821
