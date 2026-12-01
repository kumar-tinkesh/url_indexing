"""All credit changes go through here so balance and ledger never drift apart.

Every function locks the user row (SELECT ... FOR UPDATE) so two parallel
requests can't both spend the same credits. Caller commits.
"""

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.modules.credits.models import CreditReason, CreditTransaction
from app.modules.credits.schemas import AdjustAction
from app.modules.users.models import User


class InsufficientCredits(Exception):
    pass


def _lock_user(db: Session, user_id: int) -> User:
    return db.execute(select(User).where(User.id == user_id).with_for_update()).scalar_one()


def change_credits(
    db: Session,
    user_id: int,
    amount: int,
    reason: str,
    note: str | None = None,
    created_by_id: int | None = None,
    submission_id: int | None = None,
) -> CreditTransaction:
    """amount > 0 adds, amount < 0 spends. Raises InsufficientCredits if balance would go < 0."""
    user = _lock_user(db, user_id)
    new_balance = user.credits + amount
    if new_balance < 0:
        raise InsufficientCredits(f"Balance {user.credits}, needed {-amount}")
    user.credits = new_balance
    txn = CreditTransaction(
        user_id=user_id,
        amount=amount,
        balance_after=new_balance,
        reason=reason,
        note=note,
        created_by_id=created_by_id,
        submission_id=submission_id,
    )
    db.add(txn)
    db.flush()
    return txn


def admin_adjust(
    db: Session, user_id: int, action: AdjustAction, amount: int, admin_id: int, note: str | None
) -> CreditTransaction | None:
    """Returns None when 'set' asks for the balance the user already has."""
    if action == AdjustAction.ADD:
        delta = amount
    elif action == AdjustAction.REMOVE:
        delta = -amount
    else:  # SET
        delta = amount - _lock_user(db, user_id).credits
        if delta == 0:
            return None
    return change_credits(
        db, user_id, delta, CreditReason.ADMIN_ADJUST, note=note, created_by_id=admin_id
    )


def list_transactions(
    db: Session, user_id: int, limit: int, offset: int
) -> tuple[list[CreditTransaction], int]:
    base = select(CreditTransaction).where(CreditTransaction.user_id == user_id)
    total = db.scalar(select(func.count()).select_from(base.subquery())) or 0
    rows = db.scalars(
        base.order_by(CreditTransaction.id.desc()).limit(limit).offset(offset)
    ).all()
    return list(rows), total
