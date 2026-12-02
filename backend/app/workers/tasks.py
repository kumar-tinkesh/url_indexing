"""Background jobs. Keep these thin: logic lives in module services.

Periodic jobs are scheduled in celery_app.py (beat_schedule).
"""

import logging

from app.core.database import SessionLocal
from app.modules.submissions import index_checks
from app.modules.submissions import service as submissions_service
from app.workers.celery_app import celery_app

log = logging.getLogger(__name__)


@celery_app.task
def ping() -> str:
    """Smoke test: proves the worker is alive."""
    return "pong"


@celery_app.task(autoretry_for=(Exception,), retry_backoff=30, max_retries=3)
def send_email_task(to: str, subject: str, text: str, html: str | None = None) -> bool:
    from app.core.config import settings
    from app.core.email import send_email

    sent = send_email(to, subject, text, html)
    if not sent and settings.SMTP_HOST:
        raise RuntimeError("email not sent")  # SMTP configured but failed: retry with backoff
    return sent


@celery_app.task
def process_submission(submission_id: int) -> None:
    with SessionLocal() as db:
        submissions_service.process_submission(db, submission_id)


@celery_app.task
def run_index_checks() -> int:
    """Every few minutes: check URLs whose scheduled index check is due."""
    with SessionLocal() as db:
        n = index_checks.run_due_checks(db)
    if n:
        log.info("Checked index status of %d URL(s)", n)
    return n


@celery_app.task
def requeue_stuck_submissions() -> int:
    """Every few minutes: re-enqueue submissions stuck in queued/processing."""
    with SessionLocal() as db:
        ids = index_checks.find_stuck_submissions(db)
    for sid in ids:
        process_submission.delay(sid)
    if ids:
        log.warning("Re-queued stuck submissions: %s", ids)
    return len(ids)


@celery_app.task
def sync_site_sitemap(site_id: int, trigger: str = "schedule") -> dict | None:
    """Read one site's sitemap and auto-submit new / changed URLs."""
    from app.modules.autoindex import service as autoindex_service

    with SessionLocal() as db:
        summary = autoindex_service.sync_site(db, site_id, trigger)
    return summary.__dict__ if summary else None


@celery_app.task
def sync_due_sitemaps() -> int:
    """Every 15 min: queue a sitemap sync for each auto-index site that is due."""
    from app.modules.autoindex import service as autoindex_service

    with SessionLocal() as db:
        ids = autoindex_service.due_site_ids(db)
    for sid in ids:
        sync_site_sitemap.delay(sid, "schedule")
    if ids:
        log.info("Queued sitemap sync for %d site(s)", len(ids))
    return len(ids)
