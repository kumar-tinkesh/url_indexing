"""IndexNow engine (Bing, Yandex, Seznam, ...). One request carries up to 10,000 URLs.

Requires: key file at https://<domain>/<key>.txt (checked in Phase 3 verification).
"""

import requests

from app.core.permissions import Permission
from app.core.urls import url_host
from app.engines.base import SubmitEngine, SubmitResult
from app.integrations.indexnow import key_file_url
from app.modules.sites.models import Site

ENDPOINT = "https://api.indexnow.org/indexnow"
CHUNK = 10_000

# https://www.indexnow.org/documentation#response
STATUS_MESSAGES = {
    400: "IndexNow: bad request",
    403: "IndexNow: key not valid (key file missing or wrong)",
    422: "IndexNow: URLs don't belong to the host or key doesn't match",
    429: "IndexNow: too many requests, try again later",
}


class IndexNowEngine(SubmitEngine):
    name = "indexnow"
    label = "Bing & Yandex (IndexNow)"
    permission = Permission.BING_SUBMIT
    cost_setting = "CREDIT_COST_INDEXNOW"

    def can_submit(self, site: Site, url: str) -> str | None:
        if not site.indexnow_verified or not site.indexnow_key:
            return f"{site.domain} is not verified for IndexNow"
        if url_host(url) != site.domain:
            return f"Host must be exactly {site.domain}"
        return None

    def submit(self, site: Site, urls: list[str]) -> list[SubmitResult]:
        if not site.indexnow_key:
            return self.fail_all(urls, "Site has no IndexNow key")
        results: list[SubmitResult] = []
        for start in range(0, len(urls), CHUNK):
            chunk = urls[start : start + CHUNK]
            try:
                resp = requests.post(
                    ENDPOINT,
                    json={
                        "host": site.domain,
                        "key": site.indexnow_key,
                        "keyLocation": key_file_url(site.domain, site.indexnow_key),
                        "urlList": chunk,
                    },
                    timeout=30,
                )
            except requests.RequestException as e:
                results += self.fail_all(chunk, f"Network error: {type(e).__name__}")
                continue
            if resp.status_code in (200, 202):  # 202 = accepted, key validation pending
                results += [SubmitResult(u, True) for u in chunk]
            else:
                msg = STATUS_MESSAGES.get(resp.status_code, f"IndexNow error {resp.status_code}")
                results += self.fail_all(chunk, msg)
        return results
