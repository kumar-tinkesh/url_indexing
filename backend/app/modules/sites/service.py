"""Add / list / delete sites and verify Google + IndexNow setup."""

from datetime import UTC, datetime

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.domains import normalize_domain
from app.core.urls import InvalidURL, normalize_url
from app.integrations import indexnow
from app.integrations.google import search_console
from app.integrations.google.service_accounts import GoogleAuthFailed, load_pool
from app.modules.sites.models import Site


class SiteExists(Exception):
    pass


class TooManySites(Exception):
    pass


def list_sites(db: Session, user_id: int) -> list[Site]:
    return list(db.scalars(select(Site).where(Site.user_id == user_id).order_by(Site.domain)))


def get_site(db: Session, user_id: int, site_id: int) -> Site | None:
    return db.scalar(select(Site).where(Site.id == site_id, Site.user_id == user_id))


def pick_service_account(db: Session) -> str | None:
    """Least-used account in the pool, so Google quota is spread evenly."""
    pool = [sa.email for sa in load_pool()]
    if not pool:
        return None
    counts = dict(
        db.execute(
            select(Site.google_sa_email, func.count())
            .where(Site.google_sa_email.in_(pool))
            .group_by(Site.google_sa_email)
        ).all()
    )
    return min(pool, key=lambda email: counts.get(email, 0))


def create_site(db: Session, user_id: int, raw_domain: str) -> Site:
    """Raises InvalidDomain, SiteExists, TooManySites."""
    domain = normalize_domain(raw_domain)
    if db.scalar(select(Site.id).where(Site.user_id == user_id, Site.domain == domain)):
        raise SiteExists(domain)
    count = db.scalar(select(func.count()).where(Site.user_id == user_id)) or 0
    if count >= settings.MAX_SITES_PER_USER:
        raise TooManySites(settings.MAX_SITES_PER_USER)

    site = Site(
        user_id=user_id,
        domain=domain,
        google_sa_email=pick_service_account(db),
        indexnow_key=indexnow.generate_key(),
    )
    db.add(site)
    db.commit()
    db.refresh(site)
    return site


def delete_site(db: Session, site: Site) -> None:
    db.delete(site)
    db.commit()


def verify_google(db: Session, site: Site) -> Site:
    """Checks that our service account is Owner of a Search Console property covering the site."""
    now = datetime.now(UTC)
    site.google_checked_at = now
    if not site.google_sa_email or site.google_sa_email not in {sa.email for sa in load_pool()}:
        site.google_sa_email = pick_service_account(db)  # pool may have changed since creation

    error = None
    prop = None
    if not site.google_sa_email:
        error = "Google submission is not set up on this server yet. Contact the admin."
    else:
        try:
            entries = search_console.list_properties(site.google_sa_email)
            match = search_console.find_property(entries, site.domain)
            if match is None:
                error = (
                    f"{site.google_sa_email} has no access to {site.domain} in Search Console. "
                    "Add it as an Owner and try again."
                )
            elif match.get("permissionLevel") != search_console.OWNER:
                error = (
                    f"{site.google_sa_email} was added as '{match.get('permissionLevel')}' "
                    "but must be an Owner."
                )
            else:
                prop = match["siteUrl"]
        except (GoogleAuthFailed, search_console.SearchConsoleError) as e:
            error = str(e)

    site.google_error = error
    site.google_property = prop
    site.google_verified = error is None
    site.google_verified_at = now if error is None else None
    db.commit()
    db.refresh(site)
    return site


def verify_indexnow(db: Session, site: Site) -> Site:
    now = datetime.now(UTC)
    if not site.indexnow_key:
        site.indexnow_key = indexnow.generate_key()
    error = indexnow.check_key_file(site.domain, site.indexnow_key)
    site.indexnow_checked_at = now
    site.indexnow_error = error
    site.indexnow_verified = error is None
    site.indexnow_verified_at = now if error is None else None
    db.commit()
    db.refresh(site)
    return site


# --- sitemaps (Search Console, via the site's service account) ---


class SitemapError(Exception):
    pass


def _gsc_access(db: Session, site: Site) -> tuple:
    """(auth, property) for Search Console calls about this site."""
    if site.google_verified and site.google_sa_email and site.google_property:
        return site.google_sa_email, site.google_property
    from app.modules.gsc import service as gsc_service

    access = gsc_service.access_for_url(db, site.user_id, f"https://{site.domain}/")
    if access is None:
        access = gsc_service.access_for_url(db, site.user_id, f"http://{site.domain}/")
    if access is None:
        raise SitemapError("Verify this site for Google, or connect a Search Console account that has it")
    return access


def _to_sitemap_out(raw: dict) -> dict:
    submitted = sum(int(c.get("submitted", 0)) for c in raw.get("contents", []))
    return {
        "path": raw.get("path", ""),
        "last_submitted": raw.get("lastSubmitted"),
        "last_downloaded": raw.get("lastDownloaded"),
        "is_pending": bool(raw.get("isPending")),
        "is_index": bool(raw.get("isSitemapsIndex")),
        "warnings": int(raw.get("warnings", 0)),
        "errors": int(raw.get("errors", 0)),
        "urls_submitted": submitted if raw.get("contents") else None,
    }


def list_sitemaps(db: Session, site: Site) -> list[dict]:
    auth, prop = _gsc_access(db, site)
    try:
        raw = search_console.list_sitemaps(auth, prop)
    except (GoogleAuthFailed, search_console.SearchConsoleError) as e:
        raise SitemapError(str(e)) from e
    return [_to_sitemap_out(s) for s in raw]


def submit_sitemap(db: Session, site: Site, raw_url: str) -> str:
    """Validates the sitemap URL belongs to the site's property, then submits it."""
    auth, prop = _gsc_access(db, site)
    try:
        url = normalize_url(raw_url)
    except InvalidURL as e:
        raise SitemapError(str(e)) from None
    if not search_console.property_covers_url(prop, url):
        raise SitemapError(f"Sitemap must be inside {prop}")
    try:
        search_console.submit_sitemap(auth, prop, url)
    except (GoogleAuthFailed, search_console.SearchConsoleError) as e:
        raise SitemapError(str(e)) from e
    return url
