import logging

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.database import get_db
from app.core.deps import get_current_user, get_verified_user
from app.core.schemas import Page
from app.modules.autoindex import service
from app.modules.autoindex.schemas import AutoIndexIn, AutoIndexOut, SyncQueuedOut, TrackedUrlOut
from app.modules.sites import service as sites_service
from app.modules.sites.models import Site
from app.modules.users.models import User

log = logging.getLogger(__name__)

router = APIRouter(tags=["auto-index"])


def _own_site(site_id: int, user: User, db: Session) -> Site:
    site = sites_service.get_site(db, user.id, site_id)
    if site is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Site not found")
    return site


def _out(db: Session, site: Site) -> AutoIndexOut:
    from app.modules.gsc.service import get_connection

    conn = get_connection(db, site.user_id)
    hook = None
    if site.sync_hook_token:
        hook = f"{settings.PUBLIC_API_URL.rstrip('/')}/api/hooks/sitemap-sync/{site.sync_hook_token}"
    return AutoIndexOut(
        enabled=site.auto_index_enabled,
        sitemap_url=site.sitemap_url or service.default_sitemap_url(site),
        indexnow=site.auto_indexnow,
        gsc_sitemap=site.auto_gsc_sitemap,
        skip_existing=site.auto_skip_existing,
        hook_url=hook,
        sync_every_hours=settings.AUTO_INDEX_SYNC_HOURS,
        last_synced_at=site.last_synced_at,
        last_sync_error=site.last_sync_error,
        last_sync_found=site.last_sync_found,
        last_sync_new=site.last_sync_new,
        indexnow_ready=site.indexnow_verified,
        google_ready=site.google_verified or (conn is not None and not conn.last_error),
        **service.counts(db, site.id),
    )


def _enqueue(site_id: int, trigger: str) -> None:
    from app.workers.tasks import sync_site_sitemap

    sync_site_sitemap.delay(site_id, trigger)


@router.get("/sites/{site_id}/autoindex", response_model=AutoIndexOut)
def get_autoindex(site_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return _out(db, _own_site(site_id, user, db))


@router.put("/sites/{site_id}/autoindex", response_model=AutoIndexOut)
def put_autoindex(
    site_id: int,
    body: AutoIndexIn,
    user: User = Depends(get_verified_user),
    db: Session = Depends(get_db),
):
    site = _own_site(site_id, user, db)
    was_enabled = site.auto_index_enabled
    try:
        site = service.update_settings(
            db, site, enabled=body.enabled, sitemap_url=body.sitemap_url, indexnow=body.indexnow,
            gsc_sitemap=body.gsc_sitemap, skip_existing=body.skip_existing,
        )
    except service.AutoIndexError as e:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, str(e)) from None
    if site.auto_index_enabled and not was_enabled and service.claim_manual_sync(site.id):
        try:
            _enqueue(site.id, "enabled")  # first sync right away
        except Exception:
            log.exception("Could not enqueue first sync for site %s", site.id)
    return _out(db, site)


@router.post("/sites/{site_id}/autoindex/sync", response_model=SyncQueuedOut)
def sync_now(site_id: int, user: User = Depends(get_verified_user), db: Session = Depends(get_db)):
    site = _own_site(site_id, user, db)
    if not site.auto_index_enabled:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Turn on auto-indexing first")
    if not service.claim_manual_sync(site.id):
        return SyncQueuedOut(
            queued=False,
            message=f"Synced moments ago. Try again in {settings.AUTO_INDEX_SYNC_COOLDOWN_SECONDS}s.",
        )
    try:
        _enqueue(site.id, "manual")
    except Exception:
        log.exception("Could not enqueue sync for site %s", site.id)
        raise HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE, "Queue unavailable, try again") from None
    return SyncQueuedOut(queued=True, message="Reading your sitemap… updates appear below in a minute.")


@router.post("/sites/{site_id}/autoindex/rotate-hook", response_model=AutoIndexOut)
def rotate_hook(site_id: int, user: User = Depends(get_verified_user), db: Session = Depends(get_db)):
    return _out(db, service.rotate_hook_token(db, _own_site(site_id, user, db)))


@router.get("/sites/{site_id}/tracked-urls", response_model=Page[TrackedUrlOut])
def tracked_urls(
    site_id: int,
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    site = _own_site(site_id, user, db)
    items, total = service.list_tracked(db, site.id, limit, offset)
    return Page(items=[TrackedUrlOut(**i) for i in items], total=total, limit=limit, offset=offset)


@router.post("/hooks/sitemap-sync/{token}", response_model=SyncQueuedOut, status_code=202)
def deploy_hook(token: str, db: Session = Depends(get_db)):
    """Called by a host after a deploy (no login; the secret token identifies the site)."""
    site = service.site_for_hook(db, token)
    if site is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Unknown hook")
    if not site.auto_index_enabled:
        return SyncQueuedOut(queued=False, message="Auto-indexing is off for this site")
    if not service.claim_manual_sync(site.id):
        return SyncQueuedOut(queued=False, message="Synced moments ago")
    try:
        _enqueue(site.id, "deploy_hook")
    except Exception:
        log.exception("Could not enqueue hook sync for site %s", site.id)
        raise HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE, "Queue unavailable") from None
    return SyncQueuedOut(queued=True, message="Sync queued")
