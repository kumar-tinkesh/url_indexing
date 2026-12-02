"""Create submissions (validate + charge) and process them (submit + refund failures).

create_submission() runs in the API request; process_submission() runs in the Celery worker.
"""

import logging
from collections import defaultdict
from datetime import UTC, datetime, timedelta

from redis.exceptions import LockError
from sqlalchemy import case, func, select
from sqlalchemy.orm import Session

from app.core.redis import get_redis
from app.core.urls import InvalidURL, normalize_url, url_host
from app.engines.base import SubmitResult
from app.engines.registry import get_engine
from app.modules.credits.models import CreditReason
from app.modules.credits.service import change_credits
from app.modules.sites.models import Site
from app.modules.submissions.models import (
    IndexStatus,
    Submission,
    SubmissionStatus,
    SubmitStatus,
    UrlItem,
)
from app.modules.submissions.schemas import RejectedUrl
from app.modules.users.models import User

log = logging.getLogger(__name__)

FIRST_INDEX_CHECK_AFTER = timedelta(days=1)  # Phase 5 rechecks start from here


class SubmissionRejected(Exception):
    """Nothing to submit. `rejected` explains why for each URL."""

    def __init__(self, message: str, rejected: list[RejectedUrl] | None = None):
        super().__init__(message)
        self.rejected = rejected or []


def validate_urls(
    db: Session, user: User, engine_name: str, raw_urls: list[str]
) -> tuple[list[tuple[str, Site]], list[RejectedUrl]]:
    """Split input into (accepted (url, site) pairs, rejected with reasons). Dedupes."""
    engine = get_engine(engine_name)
    sites = {s.domain: s for s in db.scalars(select(Site).where(Site.user_id == user.id))}

    accepted: list[tuple[str, Site]] = []
    rejected: list[RejectedUrl] = []
    seen: set[str] = set()
    for raw in raw_urls:
        if not raw.strip():
            continue
        try:
            url = normalize_url(raw)
        except InvalidURL as e:
            rejected.append(RejectedUrl(url=raw.strip()[:300], reason=str(e)))
            continue
        if url in seen:
            continue
        seen.add(url)
        site = sites.get(url_host(url))
        if site is None:
            rejected.append(RejectedUrl(url=url, reason=f"Add {url_host(url)} in My Sites first"))
            continue
        reason = engine.can_submit(site, url)
        if reason:
            rejected.append(RejectedUrl(url=url, reason=reason))
            continue
        accepted.append((url, site))
    return accepted, rejected


def create_submission(
    db: Session, user: User, engine_name: str, raw_urls: list[str]
) -> tuple[Submission, list[RejectedUrl]]:
    """Validates, charges credits and stores the batch (status=queued). Caller enqueues it.

    Raises SubmissionRejected, or credits.InsufficientCredits.
    """
    engine = get_engine(engine_name)
    if not user.has_permission(engine.permission):
        raise SubmissionRejected(f"You don't have access to {engine.label}")

    unique_count = len({u.strip() for u in raw_urls if u.strip()})
    if unique_count > user.max_batch_size:
        raise SubmissionRejected(
            f"Too many URLs: {unique_count}. Your limit is {user.max_batch_size} per batch."
        )

    accepted, rejected = validate_urls(db, user, engine_name, raw_urls)
    if not accepted:
        raise SubmissionRejected("No valid URLs to submit", rejected)

    site_ids = {site.id for _, site in accepted}
    cost = engine.cost_per_url * len(accepted)
    sub = Submission(
        user_id=user.id,
        site_id=next(iter(site_ids)) if len(site_ids) == 1 else None,
        engine=engine.name,
        total_urls=len(accepted),
        credits_used=cost,
        urls=[UrlItem(url=url, site_id=site.id) for url, site in accepted],
    )
    db.add(sub)
    db.flush()
    if cost:
        change_credits(
            db, user.id, -cost, CreditReason.SUBMISSION,
            note=f"{len(accepted)} URL(s) via {engine.label}", submission_id=sub.id,
        )  # raises InsufficientCredits -> caller rolls back
    db.commit()
    db.refresh(sub)
    return sub, rejected


def _refund(db: Session, sub: Submission, failed: int, note: str) -> None:
    amount = failed * get_engine(sub.engine).cost_per_url
    if amount <= 0:
        return
    change_credits(db, sub.user_id, amount, CreditReason.REFUND, note=note, submission_id=sub.id)
    sub.credits_refunded += amount


def fail_whole_submission(db: Session, sub: Submission, error: str) -> None:
    """E.g. the queue was unreachable: mark every pending URL failed and refund."""
    pending = [u for u in sub.urls if u.submit_status == SubmitStatus.PENDING]
    for item in pending:
        item.submit_status = SubmitStatus.FAILED
        item.submit_error = error
    _refund(db, sub, len(pending), f"Refund: {error}")
    _finalize(sub)
    db.commit()


def _log_submit(db: Session, sub: Submission, item: UrlItem, site: Site | None, r: SubmitResult) -> None:
    """Timeline event for one URL's submit result, with a link to verify it."""
    from app.modules.activity import service as activity
    from app.modules.activity.models import EventKind, EventLevel

    engine = get_engine(sub.engine)
    if sub.engine == "indexnow":
        ref, label = activity.bing_search_link(item.url), "Check on Bing"
    else:
        ref = activity.gsc_inspect_link(site.google_property if site else None, item.url)
        label = "Search Console"
    if r.ok:
        level, msg = EventLevel.SUCCESS, f"Sent to {engine.label}"
    else:
        level, msg = EventLevel.ERROR, f"{engine.label}: {r.error or 'failed'} (credit refunded)"
    activity.add_event(
        db, user_id=sub.user_id, site_id=item.site_id, url=item.url, url_item_id=item.id,
        kind=EventKind.SUBMITTED, level=level, message=msg, ref_url=ref, ref_label=label,
        data={"engine": sub.engine, "submission_id": sub.id, "ok": r.ok, "error": r.error},
    )


def _finalize(sub: Submission) -> None:
    sub.submitted_count = sum(u.submit_status == SubmitStatus.SUBMITTED for u in sub.urls)
    sub.failed_count = sum(u.submit_status == SubmitStatus.FAILED for u in sub.urls)
    if sub.submitted_count + sub.failed_count == sub.total_urls:
        sub.status = SubmissionStatus.DONE if sub.submitted_count else SubmissionStatus.FAILED


PROCESS_LOCK_TTL = 60 * 60  # seconds; if a worker dies, the lock frees itself after this


def process_submission(db: Session, submission_id: int) -> None:
    """Worker entry point. Safe to re-run: only URLs still 'pending' are sent.

    A Redis lock makes sure only one worker processes a submission at a time
    (the stuck-submission sweeper may enqueue it again while it's still running).
    """
    lock = get_redis().lock(f"submission:{submission_id}", timeout=PROCESS_LOCK_TTL)
    if not lock.acquire(blocking=False):
        log.info("Submission %s is already being processed", submission_id)
        return
    try:
        _process(db, submission_id)
    finally:
        try:
            lock.release()
        except LockError:
            pass  # expired already


def _process(db: Session, submission_id: int) -> None:
    sub = db.get(Submission, submission_id)
    if sub is None or sub.status in (SubmissionStatus.DONE, SubmissionStatus.FAILED):
        return
    sub.status = SubmissionStatus.PROCESSING
    db.commit()

    engine = get_engine(sub.engine)
    by_site: dict[int | None, list[UrlItem]] = defaultdict(list)
    for item in sub.urls:
        if item.submit_status == SubmitStatus.PENDING:
            by_site[item.site_id].append(item)

    for site_id, items in by_site.items():
        urls = [i.url for i in items]
        site = db.get(Site, site_id) if site_id else None
        if site is None:
            results = engine.fail_all(urls, "Site was deleted")
        else:
            try:
                results = engine.submit(site, urls)
            except Exception:
                log.exception("Engine %s crashed on submission %s", engine.name, sub.id)
                results = engine.fail_all(urls, "Internal error while submitting")

        by_url: dict[str, SubmitResult] = {r.url: r for r in results}
        now = datetime.now(UTC)
        failed = 0
        for item in items:
            r = by_url.get(item.url) or SubmitResult(item.url, False, "No result from engine")
            if r.ok:
                item.submit_status = SubmitStatus.SUBMITTED
                item.submitted_at = now
                item.next_check_at = now + FIRST_INDEX_CHECK_AFTER
            else:
                item.submit_status = SubmitStatus.FAILED
                item.submit_error = r.error
                failed += 1
            _log_submit(db, sub, item, site, r)
        if failed:
            _refund(db, sub, failed, f"Refund: {failed} URL(s) failed")
        _finalize(sub)
        db.commit()  # save progress per site

    _finalize(sub)
    db.commit()


# --- reads ---


def list_submissions(db: Session, user_id: int, limit: int, offset: int):
    base = select(Submission).where(Submission.user_id == user_id)
    total = db.scalar(select(func.count()).select_from(base.subquery())) or 0
    rows = db.scalars(base.order_by(Submission.id.desc()).limit(limit).offset(offset)).all()
    return list(rows), total


def get_submission(db: Session, user_id: int, submission_id: int) -> Submission | None:
    return db.scalar(
        select(Submission).where(Submission.id == submission_id, Submission.user_id == user_id)
    )


def stats(db: Session, user_id: int) -> dict:
    row = db.execute(
        select(
            func.count(UrlItem.id),
            func.count(case((UrlItem.submit_status == SubmitStatus.SUBMITTED, 1))),
            func.count(case((UrlItem.submit_status == SubmitStatus.FAILED, 1))),
            func.count(case((UrlItem.index_status == IndexStatus.INDEXED, 1))),
        )
        .join(Submission, UrlItem.submission_id == Submission.id)
        .where(Submission.user_id == user_id)
    ).one()
    return {"total_urls": row[0], "submitted": row[1], "failed": row[2], "indexed": row[3]}
