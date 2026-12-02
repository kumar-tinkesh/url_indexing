"""Timeline events + the "proof" links shown next to them.

Writers call add_event() and commit with their own transaction. Readers: the activity router.
"""

from urllib.parse import quote, urlencode

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.modules.activity.models import UrlEvent


def add_event(
    db: Session,
    *,
    user_id: int,
    kind: str,
    level: str,
    message: str,
    site_id: int | None = None,
    url: str | None = None,
    url_item_id: int | None = None,
    ref_url: str | None = None,
    ref_label: str | None = None,
    data: dict | None = None,
) -> UrlEvent:
    event = UrlEvent(
        user_id=user_id,
        site_id=site_id,
        url=url,
        url_item_id=url_item_id,
        kind=kind,
        level=level,
        message=message[:500],
        ref_url=ref_url,
        ref_label=ref_label[:80] if ref_label else None,
        data=data,
    )
    db.add(event)
    return event


# --- links (all open in the user's own browser; nothing is fetched by us) ---


def gsc_inspect_link(prop: str | None, url: str) -> str:
    """Search Console URL Inspection for `url` (shows index status + "Request indexing")."""
    if not prop:
        return "https://search.google.com/search-console"
    return "https://search.google.com/search-console/inspect?" + urlencode(
        {"resource_id": prop, "id": url}
    )


def gsc_sitemaps_link(prop: str | None) -> str:
    if not prop:
        return "https://search.google.com/search-console/sitemaps"
    return "https://search.google.com/search-console/sitemaps?" + urlencode({"resource_id": prop})


def google_search_link(url: str) -> str:
    return "https://www.google.com/search?q=" + quote(f"site:{url}", safe="")


def bing_search_link(url: str) -> str:
    return "https://www.bing.com/search?q=" + quote(f"url:{url}", safe="")


# --- reads ---


def list_events(
    db: Session,
    user_id: int,
    *,
    site_id: int | None = None,
    url: str | None = None,
    site_only: bool = False,
    level: str | None = None,
    before_id: int | None = None,
    limit: int = 50,
) -> tuple[list[UrlEvent], int]:
    """Newest first. `before_id` pages back in time."""
    q = select(UrlEvent).where(UrlEvent.user_id == user_id)
    if site_id is not None:
        q = q.where(UrlEvent.site_id == site_id)
    if url is not None:
        q = q.where(UrlEvent.url == url)
    if site_only:
        q = q.where(UrlEvent.url.is_(None))
    if level:
        q = q.where(UrlEvent.level == level)
    total = db.scalar(select(func.count()).select_from(q.subquery())) or 0
    if before_id is not None:
        q = q.where(UrlEvent.id < before_id)
    rows = db.scalars(q.order_by(UrlEvent.id.desc()).limit(limit)).all()
    return list(rows), total
