from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    email: str
    full_name: str | None
    role: str
    is_active: bool
    email_verified: bool
    email_notifications: bool
    credits: int
    permissions: dict[str, bool]
    max_batch_size: int
    created_at: datetime


class ProfileUpdateIn(BaseModel):
    full_name: str | None = Field(default=None, max_length=255)
    email_notifications: bool | None = None


class PasswordChangeIn(BaseModel):
    current_password: str = Field(max_length=72)
    new_password: str = Field(min_length=8, max_length=72)


class AccountDeleteIn(BaseModel):
    password: str = Field(max_length=72)
