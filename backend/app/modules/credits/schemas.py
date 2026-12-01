from datetime import datetime
from enum import StrEnum

from pydantic import BaseModel, ConfigDict, Field


class CreditTxnOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    amount: int
    balance_after: int
    reason: str
    note: str | None
    created_by_id: int | None
    submission_id: int | None
    created_at: datetime


class BalanceOut(BaseModel):
    credits: int


class AdjustAction(StrEnum):
    ADD = "add"
    REMOVE = "remove"
    SET = "set"


class CreditAdjustIn(BaseModel):
    """Admin: add N, remove N, or set balance to exactly N."""

    action: AdjustAction
    amount: int = Field(ge=0, le=10_000_000)
    note: str | None = Field(default=None, max_length=500)
