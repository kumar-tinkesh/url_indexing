"""Google Indexing API engine.

Requires: the site's assigned service account is Owner of its Search Console property
(checked in Phase 3 verification). One API call per URL; per-account daily quota is
tracked in Redis so we stop before Google starts returning 429s.
"""

import logging
from datetime import datetime
from zoneinfo import ZoneInfo

import requests

from app.core.config import settings
from app.core.permissions import Permission
from app.core.redis import get_redis
from app.engines.base import SubmitEngine, SubmitResult
from app.integrations.google.search_console import property_covers_url
from app.integrations.google.service_accounts import GoogleAuthFailed, access_token
from app.modules.sites.models import Site

log = logging.getLogger(__name__)

SCOPE = "https://www.googleapis.com/auth/indexing"
PUBLISH_URL = "https://indexing.googleapis.com/v3/urlNotifications:publish"
QUOTA_MSG = "Google daily quota reached for this site's account. Try again tomorrow."


def _quota_key(email: str) -> str:
    # Google quotas reset at midnight Pacific time.
    day = datetime.now(ZoneInfo("America/Los_Angeles")).strftime("%Y-%m-%d")
    return f"gquota:{email}:{day}"


def take_quota(email: str) -> bool:
    r = get_redis()
    key = _quota_key(email)
    used = r.incr(key)
    if used == 1:
        r.expire(key, 60 * 60 * 48)
    if used > settings.GOOGLE_DAILY_QUOTA_PER_ACCOUNT:
        r.decr(key)
        return False
    return True


def mark_quota_exhausted(email: str) -> None:
    get_redis().set(_quota_key(email), settings.GOOGLE_DAILY_QUOTA_PER_ACCOUNT, ex=60 * 60 * 48)


def _error_message(resp: requests.Response) -> str:
    try:
        msg = resp.json()["error"]["message"]
    except (ValueError, KeyError, TypeError):
        msg = resp.text[:200]
    return f"Google API error {resp.status_code}: {msg}"


class GoogleIndexingEngine(SubmitEngine):
    name = "google"
    label = "Google (Indexing API)"
    permission = Permission.GOOGLE_SUBMIT
    cost_setting = "CREDIT_COST_GOOGLE"

    def can_submit(self, site: Site, url: str) -> str | None:
        if not site.google_verified or not site.google_property:
            return f"{site.domain} is not verified for Google"
        if not property_covers_url(site.google_property, url):
            return f"Outside your Search Console property {site.google_property}"
        return None

    def submit(self, site: Site, urls: list[str]) -> list[SubmitResult]:
        email = site.google_sa_email
        if not email:
            return self.fail_all(urls, "Site has no Google service account")
        try:
            token = access_token(email, [SCOPE])
        except GoogleAuthFailed as e:
            return self.fail_all(urls, str(e))

        results: list[SubmitResult] = []
        for i, url in enumerate(urls):
            if not take_quota(email):
                return results + self.fail_all(urls[i:], QUOTA_MSG)
            try:
                resp = requests.post(
                    PUBLISH_URL,
                    json={"url": url, "type": "URL_UPDATED"},
                    headers={"Authorization": f"Bearer {token}"},
                    timeout=20,
                )
            except requests.RequestException as e:
                results.append(SubmitResult(url, False, f"Network error: {type(e).__name__}"))
                continue
            if resp.status_code == 200:
                results.append(SubmitResult(url, True))
            elif resp.status_code == 429:
                mark_quota_exhausted(email)
                return results + self.fail_all(urls[i:], QUOTA_MSG)
            else:
                log.warning("Google publish failed for %s: %s", url, resp.text[:300])
                results.append(SubmitResult(url, False, _error_message(resp)))
        return results
