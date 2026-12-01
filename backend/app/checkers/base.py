"""Interface for anything that can tell whether a URL is in Google's index.

- gsc_inspection: Search Console URL Inspection via the site's service account (exact).
- serper:         "site:" Google search via a SERP API (approximate, works for any URL).
"""

from abc import ABC, abstractmethod
from dataclasses import dataclass
from datetime import datetime
from urllib.parse import urlsplit

from app.modules.sites.models import Site


@dataclass
class CheckResult:
    indexed: bool | None  # None = the check itself failed; it will be retried later
    detail: str | None = None  # human-readable, e.g. "Crawled - currently not indexed"
    last_crawl_at: datetime | None = None


class IndexChecker(ABC):
    source: str  # stored on each URL as index_source

    @abstractmethod
    def check(self, url: str, site: Site | None) -> CheckResult: ...


def comparable(url: str) -> str:
    """Loose form for matching search results: no scheme, no www., no trailing slash."""
    p = urlsplit(url.strip())
    host = (p.hostname or "").lower().removeprefix("www.")
    path = p.path.rstrip("/")
    return f"{host}{path}" + (f"?{p.query}" if p.query else "")
