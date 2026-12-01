"""Search Console URL Inspection, called as the site's service account.

Works for sites verified for Google (our service account is Owner of the property),
so users don't have to connect their Google account. Quota: 2,000 inspections/day
per property (tracked in Redis), 600/minute.
"""

import logging
from datetime import datetime
from zoneinfo import ZoneInfo

from app.checkers.base import CheckResult, IndexChecker
from app.core.config import settings
from app.core.redis import get_redis
from app.integrations.google import search_console
from app.integrations.google.service_accounts import GoogleAuthFailed
from app.modules.sites.models import Site

log = logging.getLogger(__name__)

INDEXED_VERDICTS = {"PASS", "PARTIAL"}  # PASS = indexed; PARTIAL = indexed with warnings


def _quota_key(prop: str) -> str:
    day = datetime.now(ZoneInfo("America/Los_Angeles")).strftime("%Y-%m-%d")
    return f"gscq:{prop}:{day}"


def take_quota(prop: str) -> bool:
    r = get_redis()
    key = _quota_key(prop)
    used = r.incr(key)
    if used == 1:
        r.expire(key, 60 * 60 * 48)
    if used > settings.GSC_INSPECTIONS_PER_DAY:
        r.decr(key)
        return False
    return True


def can_inspect(site: Site | None) -> bool:
    return bool(site and site.google_verified and site.google_sa_email and site.google_property)


def _parse_time(value: str | None) -> datetime | None:
    if not value:
        return None
    try:
        return datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return None


class GscInspectionChecker(IndexChecker):
    source = "gsc"

    def check(self, url: str, site: Site | None) -> CheckResult:
        if not can_inspect(site):
            return CheckResult(None, "Site is not verified for Google")
        if not take_quota(site.google_property):
            return CheckResult(None, "Search Console daily inspection quota reached")
        try:
            result = search_console.inspect_url(site.google_sa_email, site.google_property, url)
        except (GoogleAuthFailed, search_console.SearchConsoleError) as e:
            log.warning("URL inspection failed for %s: %s", url, e)
            return CheckResult(None, str(e))
        status = result.get("indexStatusResult", {})
        verdict = status.get("verdict")
        return CheckResult(
            indexed=verdict in INDEXED_VERDICTS,
            detail=status.get("coverageState") or verdict,
            last_crawl_at=_parse_time(status.get("lastCrawlTime")),
        )
