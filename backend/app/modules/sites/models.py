from datetime import datetime

from sqlalchemy import Boolean, DateTime, ForeignKey, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base, TimestampMixin


class Site(TimestampMixin, Base):
    """A website the user owns. URLs are submitted only for verified sites."""

    __tablename__ = "sites"
    __table_args__ = (UniqueConstraint("user_id", "domain"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    domain: Mapped[str] = mapped_column(String(255))  # normalized host, e.g. "www.example.com"

    # --- Google ---
    # Service account from our pool assigned to this site. User adds it as Owner in Search Console.
    google_sa_email: Mapped[str | None] = mapped_column(String(255), index=True)
    # Matched Search Console property, e.g. "sc-domain:example.com" or "https://www.example.com/"
    google_property: Mapped[str | None] = mapped_column(String(500))
    google_verified: Mapped[bool] = mapped_column(Boolean, default=False)
    google_verified_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    google_checked_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    google_error: Mapped[str | None] = mapped_column(Text)

    # --- IndexNow (Bing, Yandex) ---
    # Key file must be served at https://<domain>/<key>.txt
    indexnow_key: Mapped[str | None] = mapped_column(String(64))
    indexnow_verified: Mapped[bool] = mapped_column(Boolean, default=False)
    indexnow_verified_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    indexnow_checked_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    indexnow_error: Mapped[str | None] = mapped_column(Text)

    # --- Auto-indexing from the sitemap (modules/autoindex) ---
    sitemap_url: Mapped[str | None] = mapped_column(Text)
    auto_index_enabled: Mapped[bool] = mapped_column(Boolean, default=False, server_default="false")
    auto_indexnow: Mapped[bool] = mapped_column(Boolean, default=True, server_default="true")
    auto_gsc_sitemap: Mapped[bool] = mapped_column(Boolean, default=True, server_default="true")
    # First sync only records what's already in the sitemap, without submitting it.
    auto_skip_existing: Mapped[bool] = mapped_column(Boolean, default=False, server_default="false")
    # Secret in the deploy-webhook URL (Netlify / Vercel / GitHub call it after a deploy).
    sync_hook_token: Mapped[str | None] = mapped_column(String(64), unique=True)
    last_synced_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), index=True)
    last_sync_error: Mapped[str | None] = mapped_column(Text)
    last_sync_found: Mapped[int | None] = mapped_column()  # URLs in the sitemap
    last_sync_new: Mapped[int | None] = mapped_column()  # new or changed URLs
