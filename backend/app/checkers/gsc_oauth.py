"""Search Console URL Inspection with the user's own Google account (OAuth).

Used for sites that aren't verified via our service account but whose owner connected
Search Console. Same 2,000/day per-property quota counter as the service-account checker.
"""

import logging

from app.checkers.base import CheckResult, IndexChecker
from app.checkers.gsc_inspection import INDEXED_VERDICTS, _parse_time, take_quota
from app.core.database import SessionLocal
from app.integrations.google import search_console
from app.modules.gsc import service as gsc_service
from app.modules.sites.models import Site

log = logging.getLogger(__name__)


class GscOAuthChecker(IndexChecker):
    source = "gsc_oauth"

    def check(self, url: str, site: Site | None) -> CheckResult:
        if site is None:
            return CheckResult(None, "Site was deleted")
        with SessionLocal() as db:
            access = gsc_service.access_for_url(db, site.user_id, url)
        if access is None:
            return CheckResult(None, "No connected Search Console property covers this URL")
        auth, prop = access
        if not take_quota(prop):
            return CheckResult(None, "Search Console daily inspection quota reached")
        try:
            result = search_console.inspect_url(auth, prop, url)
        except search_console.SearchConsoleError as e:
            log.warning("OAuth URL inspection failed for %s: %s", url, e)
            return CheckResult(None, str(e))
        status = result.get("indexStatusResult", {})
        verdict = status.get("verdict")
        return CheckResult(
            indexed=verdict in INDEXED_VERDICTS,
            detail=status.get("coverageState") or verdict,
            last_crawl_at=_parse_time(status.get("lastCrawlTime")),
        )
