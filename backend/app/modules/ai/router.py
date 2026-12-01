from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.database import get_db
from app.core.deps import get_current_user, get_verified_user
from app.core.permissions import Permission
from app.integrations.llm import get_llm
from app.modules.ai import service
from app.modules.ai.schemas import AiStatus, PageAuditOut, PageCheckIn
from app.modules.credits.service import InsufficientCredits
from app.modules.users.models import User

router = APIRouter(prefix="/ai", tags=["ai"])
def _ai_user(user: User = Depends(get_verified_user)) -> User:
    if not user.has_permission(Permission.AI_TOOLS):
        raise HTTPException(status.HTTP_403_FORBIDDEN, "AI page checks are not enabled for your account")
    return user


def _out(audit, cached: bool) -> PageAuditOut:
    """A cached result costs nothing this time, so report 0 charged."""
    update = {"cached": True, "credits_charged": 0} if cached else {}
    return PageAuditOut.model_validate(audit).model_copy(update=update)


def _run(db: Session, user: User, url: str, item=None) -> PageAuditOut:
    try:
        audit, cached = service.run_audit(db, user, url, item)
    except service.AuditRejected as e:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, str(e)) from None
    except InsufficientCredits:
        db.rollback()
        raise HTTPException(status.HTTP_402_PAYMENT_REQUIRED, "Not enough credits") from None
    return _out(audit, cached)


@router.get("/status", response_model=AiStatus)
def ai_status(user: User = Depends(get_current_user)):
    llm = get_llm()
    return AiStatus(
        enabled=llm is not None,
        provider=llm.name if llm else None,
        cost_per_check=settings.CREDIT_COST_AI_AUDIT if llm else 0,
        allowed=user.has_permission(Permission.AI_TOOLS),
        cache_hours=settings.AI_AUDIT_CACHE_HOURS,
    )


@router.post("/page-check", response_model=PageAuditOut)
def page_check(body: PageCheckIn, user: User = Depends(_ai_user), db: Session = Depends(get_db)):
    """Audit one of your pages (e.g. before submitting it)."""
    return _run(db, user, body.url)


@router.post("/diagnose/{url_item_id}", response_model=PageAuditOut)
def diagnose(url_item_id: int, user: User = Depends(_ai_user), db: Session = Depends(get_db)):
    """'Why isn't this submitted URL indexed?' Uses Google's status for that URL too."""
    item = service.get_url_item(db, user.id, url_item_id)
    if item is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "URL not found")
    return _run(db, user, item.url, item)


@router.get("/audits", response_model=list[PageAuditOut])
def audits(
    limit: int = Query(20, ge=1, le=100),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return [_out(a, False) for a in service.list_audits(db, user.id, limit)]
