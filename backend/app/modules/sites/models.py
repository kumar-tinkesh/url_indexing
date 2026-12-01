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
