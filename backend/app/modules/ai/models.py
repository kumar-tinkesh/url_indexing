from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, Integer, String, Text, func
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class PageAudit(Base):
    """One AI page check. Also serves as a cache (same user + URL within AI_AUDIT_CACHE_HOURS)."""

    __tablename__ = "page_audits"

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    url: Mapped[str] = mapped_column(Text)
    # Set when run as "why not indexed?" for a submitted URL
    url_item_id: Mapped[int | None] = mapped_column(
        ForeignKey("url_items.id", ondelete="SET NULL"), index=True
    )
    facts: Mapped[dict] = mapped_column(JSONB)
    google: Mapped[dict | None] = mapped_column(JSONB)  # Google's status at the time, if known
    analysis: Mapped[dict] = mapped_column(JSONB)  # {verdict, summary, issues[], next_steps[]}
    source: Mapped[str] = mapped_column(String(20))  # "llm" or "rules"
    credits_charged: Mapped[int] = mapped_column(Integer, default=0)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), index=True
    )
