from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base, TimestampMixin


class GscConnection(TimestampMixin, Base):
    """A user's own Google account connected via OAuth (one per user)."""

    __tablename__ = "gsc_connections"

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), unique=True, index=True
    )
    google_email: Mapped[str | None] = mapped_column(String(255))
    refresh_token_enc: Mapped[str] = mapped_column(Text)  # Fernet-encrypted (core/crypto.py)
    scopes: Mapped[str | None] = mapped_column(Text)
    last_error: Mapped[str | None] = mapped_column(Text)  # e.g. access revoked -> reconnect
    last_used_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
