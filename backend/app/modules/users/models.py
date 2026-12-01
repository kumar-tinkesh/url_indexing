from datetime import datetime
from enum import StrEnum

from sqlalchemy import Boolean, DateTime, Integer, String
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.core.permissions import DEFAULT_MAX_BATCH_SIZE, DEFAULT_PERMISSIONS
from app.db.base import Base, TimestampMixin


class Role(StrEnum):
    ADMIN = "admin"
    USER = "user"


class User(TimestampMixin, Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(primary_key=True)
    email: Mapped[str] = mapped_column(String(255), unique=True, index=True)
    password_hash: Mapped[str] = mapped_column(String(255))
    full_name: Mapped[str | None] = mapped_column(String(255))
    role: Mapped[str] = mapped_column(String(20), default=Role.USER)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    email_verified: Mapped[bool] = mapped_column(Boolean, default=False)
    email_verified_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    email_notifications: Mapped[bool] = mapped_column(Boolean, default=True)
    # Bumped on password change/reset -> all existing sessions stop working
    token_version: Mapped[int] = mapped_column(Integer, default=0)

    # Current balance. Every change is logged in credit_transactions.
    credits: Mapped[int] = mapped_column(Integer, default=0)

    # e.g. {"google_submit": true, "api_access": false}
    permissions: Mapped[dict] = mapped_column(JSONB, default=lambda: dict(DEFAULT_PERMISSIONS))
    max_batch_size: Mapped[int] = mapped_column(Integer, default=DEFAULT_MAX_BATCH_SIZE)

    def has_permission(self, perm: str) -> bool:
        if self.role == Role.ADMIN:
            return True
        return bool(self.permissions.get(perm, DEFAULT_PERMISSIONS.get(perm, False)))
