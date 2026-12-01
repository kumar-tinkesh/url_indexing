"""Admin user management: block, role, permissions, batch limit (+ audit log)."""

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.permissions import PERMISSION_INFO
from app.modules.admin.models import AdminAuditLog
from app.modules.admin.schemas import AdminUserUpdateIn
from app.modules.sites.models import Site
from app.modules.submissions import service as submissions_service
from app.modules.submissions.models import Submission
from app.modules.users.models import Role, User


class AdminActionError(Exception):
    pass


def _other_active_admins(db: Session, exclude_id: int) -> int:
    return db.scalar(
        select(func.count()).where(
            User.role == Role.ADMIN, User.is_active.is_(True), User.id != exclude_id
        )
    ) or 0


def update_user(db: Session, admin: User, target: User, body: AdminUserUpdateIn) -> User:
    """Applies the changes, writes one audit entry, commits. Raises AdminActionError."""
    changes: dict[str, list] = {}
    is_self = admin.id == target.id

    if body.is_active is not None and body.is_active != target.is_active:
        if not body.is_active:
            if is_self:
                raise AdminActionError("You can't block your own account")
            if target.role == Role.ADMIN and _other_active_admins(db, target.id) == 0:
                raise AdminActionError("Can't block the last active admin")
        changes["is_active"] = [target.is_active, body.is_active]
        target.is_active = body.is_active

    if body.role is not None and body.role != target.role:
        if body.role != Role.ADMIN:
            if is_self:
                raise AdminActionError("You can't remove your own admin role")
            if target.is_active and _other_active_admins(db, target.id) == 0:
                raise AdminActionError("Can't demote the last active admin")
        changes["role"] = [target.role, str(body.role)]
        target.role = body.role

    if body.permissions:
        unknown = set(body.permissions) - set(PERMISSION_INFO)
        if unknown:
            raise AdminActionError(f"Unknown permission(s): {', '.join(sorted(unknown))}")
        merged = dict(target.permissions)
        for key, value in body.permissions.items():
            if bool(merged.get(key, False)) != value:
                changes[f"permissions.{key}"] = [bool(merged.get(key, False)), value]
                merged[key] = value
        target.permissions = merged  # new dict so SQLAlchemy sees the JSONB change

    if body.max_batch_size is not None and body.max_batch_size != target.max_batch_size:
        changes["max_batch_size"] = [target.max_batch_size, body.max_batch_size]
        target.max_batch_size = body.max_batch_size

    if body.email_verified is not None and body.email_verified != target.email_verified:
        changes["email_verified"] = [target.email_verified, body.email_verified]
        if body.email_verified:
            from app.modules.auth.service import mark_verified  # grants signup bonus once

            mark_verified(db, target)
        else:
            target.email_verified = False

    if changes:
        db.add(
            AdminAuditLog(
                admin_id=admin.id, target_user_id=target.id, action="update_user", changes=changes
            )
        )
        db.commit()
        db.refresh(target)
    return target


def user_activity(db: Session, user_id: int) -> dict:
    stats = submissions_service.stats(db, user_id)
    sites = db.execute(
        select(func.count(), func.count().filter(Site.google_verified.is_(True))).where(
            Site.user_id == user_id
        )
    ).one()
    submissions = db.scalar(select(func.count()).where(Submission.user_id == user_id)) or 0
    return {
        "sites": sites[0],
        "google_verified_sites": sites[1],
        "submissions": submissions,
        "urls_submitted": stats["submitted"],
        "urls_failed": stats["failed"],
        "urls_indexed": stats["indexed"],
    }


def list_audit(db: Session, user_id: int, limit: int, offset: int) -> tuple[list[dict], int]:
    base = select(AdminAuditLog).where(AdminAuditLog.target_user_id == user_id)
    total = db.scalar(select(func.count()).select_from(base.subquery())) or 0
    rows = db.execute(
        select(AdminAuditLog, User.email)
        .outerjoin(User, AdminAuditLog.admin_id == User.id)
        .where(AdminAuditLog.target_user_id == user_id)
        .order_by(AdminAuditLog.id.desc())
        .limit(limit)
        .offset(offset)
    ).all()
    items = [
        {
            "id": log.id,
            "admin_id": log.admin_id,
            "admin_email": email,
            "action": log.action,
            "changes": log.changes,
            "created_at": log.created_at,
        }
        for log, email in rows
    ]
    return items, total


def overview(db: Session) -> dict:
    """Numbers for the admin dashboard."""
    from datetime import UTC, datetime, timedelta

    from sqlalchemy import case

    from app.core.config import settings
    from app.core.redis import get_redis
    from app.engines.google_indexing import _quota_key
    from app.integrations.google.service_accounts import load_pool
    from app.modules.ai.models import PageAudit
    from app.modules.submissions.models import IndexStatus, SubmitStatus, UrlItem

    now = datetime.now(UTC)
    day = now.replace(hour=0, minute=0, second=0, microsecond=0)
    week = now - timedelta(days=7)

    u = db.execute(select(
        func.count(),
        func.count().filter(User.is_active.is_(True)),
        func.count().filter(User.email_verified.is_(False)),
        func.count().filter(User.created_at >= week),
        func.coalesce(func.sum(User.credits), 0),
    )).one()
    s = db.execute(select(
        func.count().filter(Submission.created_at >= day),
        func.count().filter(Submission.created_at >= week),
    )).one()
    urls = db.execute(select(
        func.count().filter((UrlItem.created_at >= week) & (UrlItem.submit_status == SubmitStatus.SUBMITTED)),
        func.count().filter((UrlItem.created_at >= week) & (UrlItem.submit_status == SubmitStatus.FAILED)),
        func.count().filter(UrlItem.index_status == IndexStatus.INDEXED),
        func.count().filter(UrlItem.submit_status == SubmitStatus.SUBMITTED),
    )).one()
    ai_today = db.scalar(select(func.count()).where(PageAudit.created_at >= day)) or 0

    site_counts = dict(db.execute(select(Site.google_sa_email, func.count()).group_by(Site.google_sa_email)).all())
    r = get_redis()
    accounts = [
        {
            "email": sa.email,
            "sites": site_counts.get(sa.email, 0),
            "used_today": int(r.get(_quota_key(sa.email)) or 0),
            "limit": settings.GOOGLE_DAILY_QUOTA_PER_ACCOUNT,
        }
        for sa in load_pool()
    ]
    recent = db.execute(
        select(User.id, User.email, User.created_at, User.email_verified).order_by(User.id.desc()).limit(8)
    ).all()
    return {
        "users_total": u[0], "users_active": u[1], "users_blocked": u[0] - u[1], "users_unverified": u[2],
        "signups_7d": u[3], "credits_outstanding": int(u[4]),
        "submissions_today": s[0], "submissions_7d": s[1],
        "urls_submitted_7d": urls[0], "urls_failed_7d": urls[1],
        "urls_indexed_total": urls[2], "urls_submitted_total": urls[3],
        "ai_checks_today": ai_today, "google_accounts": accounts,
        "recent_signups": [
            {"id": i, "email": e, "created_at": c, "email_verified": v} for i, e, c, v in recent
        ],
    }
