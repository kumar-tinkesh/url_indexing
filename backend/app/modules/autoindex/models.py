from datetime import datetime

from sqlalchemy import Boolean, DateTime, ForeignKey, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base, TimestampMixin


class TrackedUrl(TimestampMixin, Base):
    """A URL seen in a site's sitemap. New or changed (lastmod) -> pending_submit."""

    __tablename__ = "tracked_urls"
    __table_args__ = (UniqueConstraint("site_id", "url"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    site_id: Mapped[int] = mapped_column(ForeignKey("sites.id", ondelete="CASCADE"), index=True)
    url: Mapped[str] = mapped_column(Text)
    lastmod: Mapped[str | None] = mapped_column(String(40))  # as written in the sitemap

    first_seen_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    last_seen_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    in_sitemap: Mapped[bool] = mapped_column(Boolean, default=True)
    pending_submit: Mapped[bool] = mapped_column(Boolean, default=False, index=True)
    last_submitted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
