"""Scheduled index checks for submitted URLs.

Each submitted URL gets checked INDEX_CHECK_DAYS after submission (default 1, 3, 7 days).
Indexed -> stop. Still not indexed after the last check -> stop with "not_indexed".
Which checker is used per URL is decided in checkers/registry.py.

Runs from Celery beat every few minutes (workers/tasks.py). URLs are "claimed" by
pushing next_check_at forward a little (a lease), so two runs never check the same URL,
and a crashed run's URLs come back on their own once the lease expires.
"""

import logging
from datetime import UTC, datetime, timedelta

from collections.abc import Callable

from sqlalchemy import func, or_, select, update
from sqlalchemy.orm import Session

from app.checkers.base import CheckResult, IndexChecker
from app.checkers.registry import checkers_for, serper_checker
from app.core.config import settings
from app.core.permissions import Permission
from app.modules.submissions.models import (
    IndexStatus,
    Submission,
    SubmissionStatus,
    SubmitStatus,
    UrlItem,
)
from app.modules.sites.models import Site
from app.modules.users.models import Role, User

log = logging.getLogger(__name__)

LEASE = timedelta(minutes=30)
RETRY_AFTER_ERROR = timedelta(hours=6)
MANUAL_RECHECK_COOLDOWN = timedelta(hours=1)
STUCK_AFTER = timedelta(minutes=15)


def check_days() -> list[int]:
    return sorted(int(d) for d in settings.INDEX_CHECK_DAYS.split(",") if d.strip())


def next_check_time(item: UrlItem, now: datetime) -> datetime | None:
    """When the next scheduled check is due, or None if all checks are done."""
    days = check_days()
    if item.check_count >= len(days) or item.submitted_at is None:
        return None
    due = item.submitted_at + timedelta(days=days[item.check_count])
    return max(due, now + timedelta(hours=1))


def _can_check():
    """SQL filter: URL owner is active, and is admin or has the index_check permission."""
    return User.is_active.is_(True) & or_(
        User.role == Role.ADMIN,
        User.permissions[Permission.INDEX_CHECK].as_boolean().is_(True),
    )


def _has_checker():
    """SQL filter: some checker can handle this URL (see checkers/registry.py)."""
    if serper_checker() is not None:
        return True  # serper works for any URL
    from app.modules.gsc.models import GscConnection

    has_oauth = (
        select(GscConnection.id)
        .where(GscConnection.user_id == Submission.user_id, GscConnection.last_error.is_(None))
        .exists()
    )
    return (Site.google_verified.is_(True) & Site.google_property.is_not(None)) | has_oauth


def claim_due(db: Session, limit: int, only_checkable: bool = True) -> list[int]:
    now = datetime.now(UTC)
    due_ids = (
        select(UrlItem.id)
        .join(Submission, UrlItem.submission_id == Submission.id)
        .join(User, Submission.user_id == User.id)
        .outerjoin(Site, UrlItem.site_id == Site.id)
        .where(
            UrlItem.submit_status == SubmitStatus.SUBMITTED,
            UrlItem.next_check_at.is_not(None),
            UrlItem.next_check_at <= now,
            _can_check(),
            _has_checker() if only_checkable else True,
        )
        .order_by(UrlItem.next_check_at)
        .limit(limit)
        .with_for_update(of=UrlItem, skip_locked=True)
    )
    ids = list(db.scalars(due_ids))
    if ids:
        db.execute(update(UrlItem).where(UrlItem.id.in_(ids)).values(next_check_at=now + LEASE))
    db.commit()
    return ids


def record_result(item: UrlItem, result: CheckResult, source: str) -> None:
    now = datetime.now(UTC)
    if result.indexed is None:  # checker error: try again later, doesn't use up a scheduled check
        item.next_check_at = now + RETRY_AFTER_ERROR
        return
    item.check_count += 1
    item.last_checked_at = now
    item.index_source = source
    item.index_detail = (result.detail or "")[:200] or None
    if result.last_crawl_at:
        item.last_crawl_at = result.last_crawl_at
    if result.indexed:
        item.index_status = IndexStatus.INDEXED
        item.next_check_at = None
    else:
        item.index_status = IndexStatus.NOT_INDEXED
        item.next_check_at = next_check_time(item, now)


SOURCE_LABELS = {"gsc": "Search Console", "gsc_oauth": "Search Console", "serper": "Google search"}


def _log_check(db: Session, item: UrlItem, result: CheckResult, source: str) -> None:
    """Timeline event for one index check (+ a "Request indexing" nudge after the last miss)."""
    from app.modules.activity import service as activity
    from app.modules.activity.models import EventKind, EventLevel

    if result.indexed is None:
        return  # checker error; retried later, nothing to show yet
    site = item.site
    prop = site.google_property if site else None
    via = SOURCE_LABELS.get(source, source or "checker")
    detail = f" ({result.detail})" if result.detail else ""
    if result.indexed:
        level, msg = EventLevel.SUCCESS, f"Indexed on Google{detail}, checked via {via}"
        ref, label = activity.google_search_link(item.url), "See on Google"
    else:
        level, msg = EventLevel.WARNING, f"Not indexed on Google yet{detail}, checked via {via}"
        ref, label = activity.gsc_inspect_link(prop, item.url), "Inspect in Search Console"
    user_id = item.submission.user_id
    activity.add_event(
        db, user_id=user_id, site_id=item.site_id, url=item.url, url_item_id=item.id,
        kind=EventKind.INDEX_CHECK, level=level, message=msg, ref_url=ref, ref_label=label,
        data={
            "source": source, "indexed": result.indexed, "detail": result.detail,
            "check": item.check_count, "of": len(check_days()),
            "last_crawl_at": result.last_crawl_at.isoformat() if result.last_crawl_at else None,
        },
    )
    if not result.indexed and item.next_check_at is None:
        activity.add_event(
            db, user_id=user_id, site_id=item.site_id, url=item.url, url_item_id=item.id,
            kind=EventKind.REQUEST_INDEXING, level=EventLevel.ACTION,
            message="Still not indexed after all checks. Run “Why not indexed?” and click "
            "“Request indexing” in Search Console",
            ref_url=activity.gsc_inspect_link(prop, item.url), ref_label="Request indexing",
        )


def refresh_indexed_count(db: Session, submission_id: int) -> None:
    db.execute(
        update(Submission)
        .where(Submission.id == submission_id)
        .values(
            indexed_count=select(func.count(UrlItem.id))
            .where(
                UrlItem.submission_id == submission_id,
                UrlItem.index_status == IndexStatus.INDEXED,
            )
            .scalar_subquery()
        )
    )


def check_item(item: UrlItem, chain: list[IndexChecker]) -> tuple[CheckResult, str]:
    """Try each checker in order until one gives an answer."""
    result, source = CheckResult(None, "No index checker available"), ""
    for checker in chain:
        try:
            result = checker.check(item.url, item.site)
        except Exception:
            log.exception("Checker %s crashed on url_item %s", checker.source, item.id)
            result = CheckResult(None)
        source = checker.source
        if result.indexed is not None:
            break
    return result, source


def run_due_checks(
    db: Session, pick: Callable[[Site | None], list[IndexChecker]] = checkers_for
) -> int:
    """Check every URL that is due (up to INDEX_CHECK_BATCH). Returns how many were checked."""
    # The SQL pre-filter mirrors checkers_for(); a custom `pick` decides for itself.
    ids = claim_due(db, settings.INDEX_CHECK_BATCH, only_checkable=pick is checkers_for)
    touched: set[int] = set()
    for item_id in ids:
        item = db.get(UrlItem, item_id)
        if item is None:
            continue
        result, source = check_item(item, pick(item.site))
        record_result(item, result, source)
        _log_check(db, item, result, source)
        touched.add(item.submission_id)
        db.commit()
    for sid in touched:
        refresh_indexed_count(db, sid)
    db.commit()
    for sid in touched:
        notify_if_complete(db, sid)
    return len(ids)


def notify_if_complete(db: Session, submission_id: int) -> bool:
    """Email the owner once, when no submitted URL has a check left. Returns True if sent."""
    from app.core import email_templates
    from app.core.email import queue_email

    sub = db.get(Submission, submission_id)
    if sub is None or sub.notified_at or sub.status != SubmissionStatus.DONE:
        return False
    remaining = db.scalar(
        select(func.count(UrlItem.id)).where(
            UrlItem.submission_id == submission_id,
            UrlItem.submit_status == SubmitStatus.SUBMITTED,
            UrlItem.next_check_at.is_not(None),
        )
    )
    if remaining:
        return False
    sub.notified_at = datetime.now(UTC)
    db.commit()
    user = db.get(User, sub.user_id)
    if user is None or not user.is_active or not user.email_notifications:
        return False
    link = f"{settings.FRONTEND_URL.rstrip('/')}/history/{sub.id}"
    queue_email(user.email, *email_templates.submission_checked(sub.id, sub.submitted_count, sub.indexed_count, link))
    return True


def request_recheck(db: Session, submission: Submission) -> int:
    """'Check now': make not-yet-indexed URLs due immediately (max once per hour each).

    Uses up one of the scheduled checks. Returns how many URLs were queued.
    """
    now = datetime.now(UTC)
    result = db.execute(
        update(UrlItem)
        .where(
            UrlItem.submission_id == submission.id,
            UrlItem.submit_status == SubmitStatus.SUBMITTED,
            UrlItem.index_status != IndexStatus.INDEXED,
            or_(
                UrlItem.last_checked_at.is_(None),
                UrlItem.last_checked_at <= now - MANUAL_RECHECK_COOLDOWN,
            ),
        )
        .values(next_check_at=now)
    )
    db.commit()
    return result.rowcount


def checker_label(db: Session, submission: Submission) -> str | None:
    """How this submission's URLs get checked: "gsc", "serper", "mixed" or None (paused)."""
    site_ids = {u.site_id for u in submission.urls if u.site_id}
    sites = [db.get(Site, sid) for sid in site_ids]
    kinds = {c[0].source if (c := checkers_for(s)) else None for s in sites} or {
        "serper" if serper_checker() else None
    }
    if len(kinds) == 1:
        return kinds.pop()
    return "mixed"


def find_stuck_submissions(db: Session) -> list[int]:
    """Queued/processing for too long (worker died, Redis lost the job...)."""
    cutoff = datetime.now(UTC) - STUCK_AFTER
    return list(
        db.scalars(
            select(Submission.id).where(
                Submission.status.in_([SubmissionStatus.QUEUED, SubmissionStatus.PROCESSING]),
                Submission.updated_at <= cutoff,
            )
        )
    )
