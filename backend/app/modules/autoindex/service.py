"""Auto-indexing: read the sitemap, find new / changed URLs, submit them, log every step.

Flow for one site (sync_site, run by the worker):
  1. read sitemap (+ child sitemaps)            -> event per new / changed URL
  2. new / changed URLs -> IndexNow submission  -> normal submission pipeline (credits, checks)
  3. re-submit the sitemap to Search Console    -> Google re-reads it
  4. reminder to click "Request indexing" in Search Console for new URLs (no API exists for it)

Google's Indexing API is NOT used here: Google allows it only for JobPosting / livestream pages.
"""

import logging
import secrets
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta

from sqlalchemy import func, select, update
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.redis import get_redis
from app.core.urls import InvalidURL, normalize_url, url_host
from app.modules.activity.models import EventKind, EventLevel
from app.modules.activity.service import add_event, gsc_inspect_link, gsc_sitemaps_link
from app.modules.autoindex.models import TrackedUrl
from app.modules.autoindex.sitemap import SitemapFetchError, read_sitemap
from app.modules.sites.models import Site
from app.modules.users.models import User

log = logging.getLogger(__name__)

SYNC_LOCK_TTL = 30 * 60


class AutoIndexError(Exception):
    pass


@dataclass
class SyncSummary:
    found: int = 0
    new: int = 0
    changed: int = 0
    submitted: int = 0
    pending: int = 0
    error: str | None = None


# --- settings ---


def default_sitemap_url(site: Site) -> str:
    return f"https://{site.domain}/sitemap.xml"


def update_settings(
    db: Session,
    site: Site,
    *,
    enabled: bool,
    sitemap_url: str | None,
    indexnow: bool,
    gsc_sitemap: bool,
    skip_existing: bool,
) -> Site:
    """Raises AutoIndexError for a bad sitemap URL."""
    raw = (sitemap_url or "").strip() or default_sitemap_url(site)
    try:
        url = normalize_url(raw)
    except InvalidURL as e:
        raise AutoIndexError(str(e)) from None
    if url_host(url) != site.domain:
        raise AutoIndexError(f"Sitemap must be on {site.domain}")
    if url != site.sitemap_url:
        site.last_synced_at = None  # read the new sitemap on the next run
    site.sitemap_url = url
    site.auto_index_enabled = enabled
    site.auto_indexnow = indexnow
    site.auto_gsc_sitemap = gsc_sitemap
    site.auto_skip_existing = skip_existing
    if enabled and not site.sync_hook_token:
        site.sync_hook_token = secrets.token_urlsafe(24)
    db.commit()
    db.refresh(site)
    return site


def rotate_hook_token(db: Session, site: Site) -> Site:
    site.sync_hook_token = secrets.token_urlsafe(24)
    db.commit()
    db.refresh(site)
    return site


def site_for_hook(db: Session, token: str) -> Site | None:
    if not token or len(token) > 64:
        return None
    site = db.scalar(select(Site).where(Site.sync_hook_token == token))
    if site is None or not secrets.compare_digest(site.sync_hook_token or "", token):
        return None
    return site


def counts(db: Session, site_id: int) -> dict:
    row = db.execute(
        select(
            func.count(TrackedUrl.id),
            func.count(TrackedUrl.id).filter(TrackedUrl.in_sitemap.is_(True)),
            func.count(TrackedUrl.id).filter(TrackedUrl.pending_submit.is_(True)),
            func.count(TrackedUrl.id).filter(TrackedUrl.last_submitted_at.is_not(None)),
        ).where(TrackedUrl.site_id == site_id)
    ).one()
    return {"tracked": row[0], "in_sitemap": row[1], "pending": row[2], "submitted": row[3]}


def list_tracked(db: Session, site_id: int, limit: int, offset: int) -> tuple[list[dict], int]:
    """Tracked URLs, newest first, with the latest known index status of each."""
    from app.modules.submissions.models import Submission, UrlItem

    total = db.scalar(select(func.count()).where(TrackedUrl.site_id == site_id)) or 0
    rows = db.scalars(
        select(TrackedUrl)
        .where(TrackedUrl.site_id == site_id)
        .order_by(TrackedUrl.first_seen_at.desc(), TrackedUrl.id.desc())
        .limit(limit)
        .offset(offset)
    ).all()
    urls = [r.url for r in rows]
    latest: dict[str, tuple[str, str | None]] = {}
    if urls:
        # Indexed by any engine wins; otherwise the most recently checked status.
        items = db.execute(
            select(UrlItem.url, UrlItem.index_status, UrlItem.index_detail, UrlItem.last_checked_at)
            .join(Submission, UrlItem.submission_id == Submission.id)
            .where(UrlItem.site_id == site_id, UrlItem.url.in_(urls))
            .order_by(UrlItem.id)
        ).all()
        for url, status, detail, checked in items:
            if latest.get(url, ("",))[0] == "indexed":
                continue
            if checked is not None or url not in latest:
                latest[url] = (status, detail)
    out = [
        {
            "url": r.url,
            "lastmod": r.lastmod,
            "first_seen_at": r.first_seen_at,
            "in_sitemap": r.in_sitemap,
            "pending_submit": r.pending_submit,
            "last_submitted_at": r.last_submitted_at,
            "index_status": latest.get(r.url, ("unknown", None))[0],
            "index_detail": latest.get(r.url, ("unknown", None))[1],
        }
        for r in rows
    ]
    return out, total


# --- scheduling ---


def due_site_ids(db: Session) -> list[int]:
    cutoff = datetime.now(UTC) - timedelta(hours=settings.AUTO_INDEX_SYNC_HOURS)
    return list(
        db.scalars(
            select(Site.id)
            .join(User, Site.user_id == User.id)
            .where(
                Site.auto_index_enabled.is_(True),
                User.is_active.is_(True),
                (Site.last_synced_at.is_(None)) | (Site.last_synced_at <= cutoff),
            )
            .order_by(Site.last_synced_at.nulls_first())
            .limit(200)
        )
    )


def claim_manual_sync(site_id: int) -> bool:
    """Cooldown for "Sync now" and the deploy webhook. True = go ahead."""
    return bool(
        get_redis().set(
            f"autoindex:cooldown:{site_id}", "1", nx=True,
            ex=settings.AUTO_INDEX_SYNC_COOLDOWN_SECONDS,
        )
    )


# --- the sync ---


def sync_site(db: Session, site_id: int, trigger: str = "schedule") -> SyncSummary | None:
    """Worker entry point. One sync per site at a time (Redis lock)."""
    lock = get_redis().lock(f"autoindex:sync:{site_id}", timeout=SYNC_LOCK_TTL)
    if not lock.acquire(blocking=False):
        log.info("Sitemap sync for site %s already running", site_id)
        return None
    try:
        return _sync(db, site_id, trigger)
    finally:
        try:
            lock.release()
        except Exception:
            pass


def _event(db: Session, site: Site, **kw) -> None:
    add_event(db, user_id=site.user_id, site_id=site.id, **kw)


def _sync(db: Session, site_id: int, trigger: str) -> SyncSummary | None:
    site = db.get(Site, site_id)
    if site is None:
        return None
    user = db.get(User, site.user_id)
    now = datetime.now(UTC)
    summary = SyncSummary()
    sitemap_url = site.sitemap_url or default_sitemap_url(site)

    try:
        result = read_sitemap(sitemap_url, site.domain)
    except SitemapFetchError as e:
        summary.error = str(e)
        site.last_synced_at = now
        site.last_sync_error = summary.error
        _event(
            db, site, kind=EventKind.SITEMAP_SYNC, level=EventLevel.ERROR,
            message=f"Could not read the sitemap: {e}", ref_url=sitemap_url, ref_label="Open sitemap",
            data={"trigger": trigger},
        )
        db.commit()
        return summary

    existing = {t.url: t for t in db.scalars(select(TrackedUrl).where(TrackedUrl.site_id == site.id))}
    first_sync = not existing
    baseline_only = first_sync and site.auto_skip_existing
    seen: set[str] = set()
    new_urls: list[str] = []

    for entry in result.entries:
        seen.add(entry.url)
        tracked = existing.get(entry.url)
        if tracked is None:
            tracked = TrackedUrl(
                site_id=site.id, url=entry.url, lastmod=entry.lastmod,
                first_seen_at=now, last_seen_at=now, in_sitemap=True,
                pending_submit=not baseline_only,
            )
            db.add(tracked)
            summary.new += 1
            if not baseline_only:
                new_urls.append(entry.url)
                _event(
                    db, site, url=entry.url, kind=EventKind.DISCOVERED, level=EventLevel.INFO,
                    message="New URL found in the sitemap",
                    ref_url=entry.url, ref_label="Open page",
                    data={"lastmod": entry.lastmod, "sitemap": sitemap_url, "trigger": trigger},
                )
            continue
        tracked.last_seen_at = now
        if not tracked.in_sitemap:
            tracked.in_sitemap = True
        if entry.lastmod and entry.lastmod != tracked.lastmod:
            old = tracked.lastmod
            tracked.lastmod = entry.lastmod
            if old is not None:  # first lastmod ever seen is not a "change"
                tracked.pending_submit = True
                summary.changed += 1
                _event(
                    db, site, url=entry.url, kind=EventKind.UPDATED, level=EventLevel.INFO,
                    message=f"Page updated (lastmod {old} → {entry.lastmod})",
                    ref_url=entry.url, ref_label="Open page",
                    data={"old_lastmod": old, "lastmod": entry.lastmod, "trigger": trigger},
                )
    for url, tracked in existing.items():
        if url not in seen and tracked.in_sitemap:
            tracked.in_sitemap = False
            tracked.pending_submit = False
    summary.found = len(result.entries)
    db.flush()

    changes = summary.new + summary.changed
    site_msg = f"Sitemap read: {summary.found} URLs"
    if baseline_only:
        site_msg += f" (first sync: {summary.new} existing URLs recorded, not submitted)"
    elif changes:
        site_msg += f", {summary.new} new, {summary.changed} updated"
    else:
        site_msg += ", nothing new"
    # Scheduled syncs that found nothing new stay quiet, so the feed isn't flooded.
    if changes or result.warnings or trigger != "schedule" or first_sync:
        _event(
            db, site, kind=EventKind.SITEMAP_SYNC,
            level=EventLevel.WARNING if result.warnings else EventLevel.SUCCESS,
            message=site_msg, ref_url=sitemap_url, ref_label="Open sitemap",
            data={
                "trigger": trigger, "found": summary.found, "new": summary.new,
                "changed": summary.changed, "sitemaps": result.sitemaps_read,
                "skipped_other_host": result.skipped_other_host,
                "skipped_invalid": result.skipped_invalid, "warnings": result.warnings[:10],
            },
        )

    summary.submitted = _submit_pending(db, site, user)

    if changes and not baseline_only and site.auto_gsc_sitemap:
        _resubmit_gsc_sitemap(db, site, sitemap_url)
    if new_urls and site.google_property:
        for url in new_urls[:50]:
            _event(
                db, site, url=url, kind=EventKind.REQUEST_INDEXING, level=EventLevel.ACTION,
                message="Optional, speeds up Google: open Search Console and click "
                "“Request indexing” (Google has no API for this)",
                ref_url=gsc_inspect_link(site.google_property, url), ref_label="Request indexing",
            )

    summary.pending = db.scalar(
        select(func.count()).where(TrackedUrl.site_id == site.id, TrackedUrl.pending_submit.is_(True))
    ) or 0
    site.last_synced_at = now
    site.last_sync_error = None
    site.last_sync_found = summary.found
    site.last_sync_new = changes
    db.commit()
    return summary


def _submit_pending(db: Session, site: Site, user: User | None) -> int:
    """Send pending URLs to IndexNow through the normal submission pipeline. Returns count sent."""
    from app.modules.credits.service import InsufficientCredits
    from app.modules.submissions.service import SubmissionRejected, create_submission

    batch = settings.AUTO_INDEX_MAX_PER_SYNC
    if user is not None and user.max_batch_size:
        batch = min(batch, user.max_batch_size)
    pending = list(
        db.scalars(
            select(TrackedUrl)
            .where(TrackedUrl.site_id == site.id, TrackedUrl.pending_submit.is_(True))
            .order_by(TrackedUrl.first_seen_at, TrackedUrl.id)
            .limit(batch)
        )
    )
    if not pending:
        return 0

    reason = None
    if not site.auto_indexnow:
        reason = "IndexNow is turned off for auto-indexing"
    elif not site.indexnow_verified:
        reason = "Site is not verified for IndexNow (Bing/Yandex). Verify it in My Sites"
    elif user is None or not user.is_active:
        reason = "Account is not active"
    elif settings.REQUIRE_EMAIL_VERIFICATION and not user.email_verified:
        reason = "Verify your email address to submit URLs"
    if reason:
        for t in pending:
            t.pending_submit = False
            _event(
                db, site, url=t.url, kind=EventKind.SKIPPED, level=EventLevel.WARNING,
                message=f"Not sent to Bing/Yandex: {reason}",
            )
        db.commit()
        return 0

    urls = [t.url for t in pending]
    db.commit()  # create_submission commits / rolls back on its own
    try:
        sub, rejected = create_submission(db, user, "indexnow", urls)
    except InsufficientCredits:
        db.rollback()
        _event(
            db, site, kind=EventKind.SKIPPED, level=EventLevel.ERROR,
            message=f"Not enough credits to submit {len(urls)} URL(s). They will be retried "
            "on the next sync.",
            ref_url="/credits", ref_label="Credits",
        )
        db.commit()
        return 0
    except SubmissionRejected as e:
        db.rollback()
        reasons = {r.url: r.reason for r in e.rejected}
        for t in db.scalars(select(TrackedUrl).where(TrackedUrl.id.in_([p.id for p in pending]))):
            t.pending_submit = False
            _event(
                db, site, url=t.url, kind=EventKind.SKIPPED, level=EventLevel.WARNING,
                message=f"Not sent: {reasons.get(t.url, str(e))}",
            )
        db.commit()
        return 0

    now = datetime.now(UTC)
    rejected_urls = {r.url for r in rejected}
    db.execute(
        update(TrackedUrl)
        .where(TrackedUrl.site_id == site.id, TrackedUrl.url.in_(urls))
        .values(pending_submit=False)
    )
    db.execute(
        update(TrackedUrl)
        .where(TrackedUrl.site_id == site.id, TrackedUrl.url.in_(set(urls) - rejected_urls))
        .values(last_submitted_at=now)
    )
    for r in rejected:
        _event(
            db, site, url=r.url, kind=EventKind.SKIPPED, level=EventLevel.WARNING,
            message=f"Not sent: {r.reason}",
        )
    db.commit()

    from app.workers.tasks import process_submission

    try:
        process_submission.delay(sub.id)
    except Exception:
        log.exception("Could not enqueue auto submission %s; the stuck-sweeper will retry", sub.id)
    return len(urls) - len(rejected_urls)


def _resubmit_gsc_sitemap(db: Session, site: Site, sitemap_url: str) -> None:
    from app.modules.sites.service import SitemapError, submit_sitemap

    try:
        submit_sitemap(db, site, sitemap_url)
    except SitemapError as e:
        _event(
            db, site, kind=EventKind.SITEMAP_SUBMIT, level=EventLevel.WARNING,
            message=f"Sitemap not re-submitted to Google Search Console: {e}",
            ref_url=gsc_sitemaps_link(site.google_property), ref_label="Search Console",
        )
        return
    except Exception:
        log.exception("Sitemap resubmit crashed for site %s", site.id)
        _event(
            db, site, kind=EventKind.SITEMAP_SUBMIT, level=EventLevel.WARNING,
            message="Sitemap not re-submitted to Google Search Console (internal error)",
        )
        return
    _event(
        db, site, kind=EventKind.SITEMAP_SUBMIT, level=EventLevel.SUCCESS,
        message="Sitemap re-submitted to Google Search Console, so Google re-reads it",
        ref_url=gsc_sitemaps_link(site.google_property), ref_label="Search Console sitemaps",
        data={"sitemap": sitemap_url},
    )
