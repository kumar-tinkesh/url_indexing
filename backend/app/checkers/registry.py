"""Picks the index checker for a URL.

Google-verified site            -> Search Console URL Inspection via our service account
Owner connected Search Console  -> URL Inspection via the user's own Google account (OAuth)
Then, as fallback / for others  -> Serper "site:" search, if SERP_API_KEY is set.
Nothing available    -> None (the URL waits; checked once something is configured).
"""

from app.checkers.base import IndexChecker
from app.checkers.gsc_inspection import GscInspectionChecker, can_inspect
from app.checkers.gsc_oauth import GscOAuthChecker
from app.core.database import SessionLocal
from app.checkers.serper import SerperChecker
from app.core.config import settings
from app.modules.sites.models import Site

_gsc = GscInspectionChecker()
_gsc_oauth = GscOAuthChecker()


def has_oauth(site: Site | None) -> bool:
    if site is None:
        return False
    from app.modules.gsc.service import get_connection

    with SessionLocal() as db:
        conn = get_connection(db, site.user_id)
        return conn is not None and not conn.last_error


def serper_checker() -> SerperChecker | None:
    if not settings.SERP_API_KEY:
        return None
    if settings.SERP_PROVIDER != "serper":
        raise ValueError(f"Unknown SERP_PROVIDER: {settings.SERP_PROVIDER}")
    return SerperChecker(settings.SERP_API_KEY)


def checkers_for(site: Site | None) -> list[IndexChecker]:
    """Checkers to try in order (next one is used if the previous check fails)."""
    chain: list[IndexChecker] = []
    if can_inspect(site):
        chain.append(_gsc)
    if has_oauth(site):
        chain.append(_gsc_oauth)
    serper = serper_checker()
    if serper:
        chain.append(serper)
    return chain
