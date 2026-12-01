from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import get_current_user
from app.core.schemas import Page
from app.modules.credits import service
from app.modules.credits.schemas import BalanceOut, CreditTxnOut
from app.modules.users.models import User

router = APIRouter(prefix="/credits", tags=["credits"])


@router.get("/balance", response_model=BalanceOut)
def balance(user: User = Depends(get_current_user)):
    return BalanceOut(credits=user.credits)


@router.get("/transactions", response_model=Page[CreditTxnOut])
def my_transactions(
    limit: int = Query(20, ge=1, le=100),
    offset: int = Query(0, ge=0),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    items, total = service.list_transactions(db, user.id, limit, offset)
    return Page(items=items, total=total, limit=limit, offset=offset)
