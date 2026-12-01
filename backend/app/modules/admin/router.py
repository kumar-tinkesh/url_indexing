"""Admin endpoints: user management (block, role, permissions, batch limit, credits)."""

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import require_admin
from app.core.permissions import PERMISSION_INFO
from app.core.schemas import Page
from app.integrations.google.service_accounts import load_pool
from app.modules.admin import service
from app.modules.admin.schemas import (
    OverviewOut,
    AdminUserDetail,
    AdminUserUpdateIn,
    AuditLogOut,
    PermissionInfo,
)
from app.modules.credits import service as credits_service
from app.modules.credits.schemas import CreditAdjustIn, CreditTxnOut
from app.modules.sites.models import Site
from app.modules.submissions import service as submissions_service
from app.modules.submissions.schemas import SubmissionOut
from app.modules.users import service as users_service
from app.modules.users.models import Role, User
from app.modules.users.schemas import UserOut

router = APIRouter(prefix="/admin", tags=["admin"])


def _get_user_or_404(db: Session, user_id: int) -> User:
    user = db.get(User, user_id)
    if user is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "User not found")
    return user


@router.get("/overview", response_model=OverviewOut)
def overview(_: User = Depends(require_admin), db: Session = Depends(get_db)):
    return service.overview(db)


# --- users ---


@router.get("/users", response_model=Page[UserOut])
def list_users(
    q: str | None = None,
    role: Role | None = None,
    active: bool | None = None,
    limit: int = Query(20, ge=1, le=100),
    offset: int = Query(0, ge=0),
    _: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    items, total = users_service.list_users(db, q, limit, offset, role=role, active=active)
    return Page(items=items, total=total, limit=limit, offset=offset)


@router.get("/users/{user_id}", response_model=AdminUserDetail)
def get_user(user_id: int, _: User = Depends(require_admin), db: Session = Depends(get_db)):
    user = _get_user_or_404(db, user_id)
    return AdminUserDetail(user=user, activity=service.user_activity(db, user_id))


@router.patch("/users/{user_id}", response_model=UserOut)
def update_user(
    user_id: int,
    body: AdminUserUpdateIn,
    admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    """Block/unblock, change role, toggle permissions, set batch limit. Audited."""
    target = _get_user_or_404(db, user_id)
    try:
        return service.update_user(db, admin, target, body)
    except service.AdminActionError as e:
        db.rollback()
        raise HTTPException(status.HTTP_400_BAD_REQUEST, str(e)) from None


@router.post("/users/{user_id}/send-password-reset")
def send_password_reset(user_id: int, _: User = Depends(require_admin), db: Session = Depends(get_db)):
    """Email the user a password reset link (admins never see or set user passwords)."""
    from app.modules.auth.service import request_password_reset

    target = _get_user_or_404(db, user_id)
    if not target.is_active:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "User is blocked")
    request_password_reset(db, target.email)
    return {"message": f"Reset link sent to {target.email}"}


@router.get("/users/{user_id}/audit", response_model=Page[AuditLogOut])
def user_audit(
    user_id: int,
    limit: int = Query(20, ge=1, le=100),
    offset: int = Query(0, ge=0),
    _: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    _get_user_or_404(db, user_id)
    items, total = service.list_audit(db, user_id, limit, offset)
    return Page(items=items, total=total, limit=limit, offset=offset)


@router.get("/users/{user_id}/submissions", response_model=Page[SubmissionOut])
def user_submissions(
    user_id: int,
    limit: int = Query(10, ge=1, le=100),
    offset: int = Query(0, ge=0),
    _: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    _get_user_or_404(db, user_id)
    items, total = submissions_service.list_submissions(db, user_id, limit, offset)
    return Page(items=items, total=total, limit=limit, offset=offset)


@router.get("/permissions", response_model=list[PermissionInfo])
def permissions(_: User = Depends(require_admin)):
    return [PermissionInfo(key=k, label=lbl, description=d) for k, (lbl, d) in PERMISSION_INFO.items()]


# --- credits ---


@router.post("/users/{user_id}/credits", response_model=UserOut)
def adjust_credits(
    user_id: int,
    body: CreditAdjustIn,
    admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    """Add / remove / set a user's credits. Logged with the admin's id and note."""
    _get_user_or_404(db, user_id)
    try:
        credits_service.admin_adjust(db, user_id, body.action, body.amount, admin.id, body.note)
    except credits_service.InsufficientCredits as e:
        db.rollback()
        raise HTTPException(status.HTTP_400_BAD_REQUEST, f"Cannot remove: {e}") from None
    db.commit()
    return _get_user_or_404(db, user_id)


@router.get("/users/{user_id}/credits/transactions", response_model=Page[CreditTxnOut])
def user_transactions(
    user_id: int,
    limit: int = Query(20, ge=1, le=100),
    offset: int = Query(0, ge=0),
    _: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    _get_user_or_404(db, user_id)
    items, total = credits_service.list_transactions(db, user_id, limit, offset)
    return Page(items=items, total=total, limit=limit, offset=offset)


# --- Google service account pool ---


@router.get("/service-accounts")
def service_accounts(_: User = Depends(require_admin), db: Session = Depends(get_db)):
    """Google service account pool and how many sites each one is assigned to."""
    counts = dict(
        db.execute(select(Site.google_sa_email, func.count()).group_by(Site.google_sa_email)).all()
    )
    return [
        {"email": sa.email, "file": sa.path.name, "sites": counts.get(sa.email, 0)}
        for sa in load_pool()
    ]
