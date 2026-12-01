"""Serper.dev Google Search API ("site:" query). Docs: https://serper.dev"""

import logging
from urllib.parse import urlsplit

import requests

from app.checkers.base import CheckResult, IndexChecker, comparable
from app.modules.sites.models import Site

log = logging.getLogger(__name__)

ENDPOINT = "https://google.serper.dev/search"


class SerperChecker(IndexChecker):
    source = "serper"

    def __init__(self, api_key: str):
        self.api_key = api_key

    def check(self, url: str, site: Site | None = None) -> CheckResult:
        p = urlsplit(url)
        query = f"site:{p.hostname}{p.path}" + (f"?{p.query}" if p.query else "")
        try:
            resp = requests.post(
                ENDPOINT,
                json={"q": query, "num": 10},
                headers={"X-API-KEY": self.api_key},
                timeout=20,
            )
        except requests.RequestException as e:
            log.warning("Serper request failed: %s", e)
            return CheckResult(None)
        if resp.status_code != 200:
            log.warning("Serper HTTP %s: %s", resp.status_code, resp.text[:200])
            return CheckResult(None)
        try:
            organic = resp.json().get("organic", [])
        except ValueError:
            return CheckResult(None)
        target = comparable(url)
        found = any(comparable(r.get("link", "")) == target for r in organic)
        return CheckResult(found, "Found in Google search" if found else "Not found in Google search")
