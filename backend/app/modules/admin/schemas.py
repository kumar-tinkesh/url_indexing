from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field

from app.core.permissions import MAX_BATCH_SIZE_LIMIT
from app.modules.users.models import Role
from app.modules.users.schemas import UserOut


class AdminUserUpdateIn(BaseModel):
    """Only fields that are sent get changed."""

    is_active: bool | None = None
    role: Role | None = None
    permissions: dict[str, bool] | None = None  # partial: only listed keys change
    max_batch_size: int | None = Field(default=None, ge=1, le=MAX_BATCH_SIZE_LIMIT)
    email_verified: bool | None = None


class PermissionInfo(BaseModel):
    key: str
    label: str
    description: str


class UserActivity(BaseModel):
    sites: int
    google_verified_sites: int
    submissions: int
    urls_submitted: int
    urls_failed: int
    urls_indexed: int


class AdminUserDetail(BaseModel):
    user: UserOut
    activity: UserActivity


class AuditLogOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    admin_id: int | None
    admin_email: str | None = None
    action: str
    changes: dict
    created_at: datetime


class OverviewOut(BaseModel):
    users_total: int
    users_active: int
    users_blocked: int
    users_unverified: int
    signups_7d: int
    submissions_today: int
    submissions_7d: int
    urls_submitted_7d: int
    urls_failed_7d: int
    urls_indexed_total: int
    urls_submitted_total: int
    credits_outstanding: int
    ai_checks_today: int
    google_accounts: list[dict]  # [{email, sites, used_today, limit}]
    recent_signups: list[dict]  # [{id, email, created_at, email_verified}]
