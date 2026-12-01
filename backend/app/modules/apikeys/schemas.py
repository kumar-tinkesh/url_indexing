from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class ApiKeyCreateIn(BaseModel):
    name: str = Field(min_length=1, max_length=100, examples=["My WordPress plugin"])


class ApiKeyOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    key_prefix: str
    revoked: bool
    last_used_at: datetime | None
    created_at: datetime


class ApiKeyCreatedOut(ApiKeyOut):
    key: str  # full key, returned only once
