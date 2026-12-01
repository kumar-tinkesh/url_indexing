"""Unit tests for index-check scheduling and the Serper checker (no DB, no network)."""

from datetime import UTC, datetime, timedelta

import pytest
import requests

from app.checkers import gsc_inspection, registry, serper
from app.checkers.base import CheckResult, comparable
from app.checkers.gsc_inspection import GscInspectionChecker
from app.checkers.serper import SerperChecker
from app.core.config import settings
from app.integrations.google import search_console
from app.integrations.google.search_console import SearchConsoleError
from app.modules.sites.models import Site
from app.modules.submissions.index_checks import check_item, next_check_time, record_result
from app.modules.submissions.models import IndexStatus, UrlItem


@pytest.mark.parametrize(
    "a, b",
    [
        ("https://www.example.com/page/", "http://example.com/page"),
        ("https://example.com/", "https://www.example.com"),
        ("https://example.com/a?x=1", "http://example.com/a/?x=1"),
    ],
)
def test_comparable_matches(a, b):
    assert comparable(a) == comparable(b)


def test_comparable_differs():
    assert comparable("https://example.com/a") != comparable("https://example.com/a/b")
    assert comparable("https://example.com/a?x=1") != comparable("https://example.com/a?x=2")


SUBMITTED = datetime(2026, 1, 1, tzinfo=UTC)


def _item(check_count=0):
    return UrlItem(url="https://example.com/a", submitted_at=SUBMITTED, check_count=check_count)


def test_schedule_1_3_7_days():
    now = SUBMITTED
    assert next_check_time(_item(0), now) == SUBMITTED + timedelta(days=1)
    assert next_check_time(_item(1), now) == SUBMITTED + timedelta(days=3)
    assert next_check_time(_item(2), now) == SUBMITTED + timedelta(days=7)
    assert next_check_time(_item(3), now) is None


def test_schedule_never_in_the_past():
    late = SUBMITTED + timedelta(days=30)
    assert next_check_time(_item(1), late) == late + timedelta(hours=1)


def test_record_result_flow():
    item = _item(0)
    record_result(item, CheckResult(False, "Discovered - currently not indexed"), "fake")
    assert (item.index_status, item.check_count) == (IndexStatus.NOT_INDEXED, 1)
    assert item.index_detail == "Discovered - currently not indexed"
    assert item.next_check_at is not None

    before = item.check_count
    record_result(item, CheckResult(None), "fake")  # checker error
    assert item.check_count == before  # doesn't use up a check

    crawl = datetime(2026, 1, 2, tzinfo=UTC)
    record_result(item, CheckResult(True, "Submitted and indexed", crawl), "gsc")
    assert item.index_status == IndexStatus.INDEXED
    assert item.next_check_at is None
    assert (item.index_source, item.last_crawl_at) == ("gsc", crawl)


class FakeResp:
    def __init__(self, status, data):
        self.status_code, self._data, self.text = status, data, str(data)

    def json(self):
        return self._data


def test_serper_checker(monkeypatch):
    calls = []

    def fake_post(url, json, headers, timeout):
        calls.append(json["q"])
        return FakeResp(200, {"organic": [{"link": "https://www.example.com/blog/post-1/"}]})

    monkeypatch.setattr(serper.requests, "post", fake_post)
    c = SerperChecker("k")
    assert c.check("https://example.com/blog/post-1").indexed is True
    assert calls[-1] == "site:example.com/blog/post-1"
    assert c.check("https://example.com/blog/post-2").indexed is False

    monkeypatch.setattr(serper.requests, "post", lambda *a, **k: FakeResp(403, {"message": "bad key"}))
    assert c.check("https://example.com/x").indexed is None

    def boom(*a, **k):
        raise requests.ConnectionError("down")

    monkeypatch.setattr(serper.requests, "post", boom)
    assert c.check("https://example.com/x").indexed is None


# --- Search Console URL Inspection ---

GSITE = Site(
    domain="www.example.com", google_verified=True, google_property="sc-domain:example.com",
    google_sa_email="sa@x.iam.gserviceaccount.com",
)


@pytest.fixture
def gsc_quota(monkeypatch):
    """Small fresh quota for the test property, cleaned up after."""
    monkeypatch.setattr(settings, "GSC_INSPECTIONS_PER_DAY", 2)
    r = gsc_inspection.get_redis()
    key = gsc_inspection._quota_key(GSITE.google_property)
    r.delete(key)
    yield
    r.delete(key)


@pytest.mark.parametrize(
    "verdict, coverage, indexed",
    [
        ("PASS", "Submitted and indexed", True),
        ("PARTIAL", "Indexed, though blocked by robots.txt", True),
        ("NEUTRAL", "URL is unknown to Google", False),
        ("FAIL", "Crawled - currently not indexed", False),
    ],
)
def test_gsc_verdicts(monkeypatch, gsc_quota, verdict, coverage, indexed):
    seen = {}

    def fake_inspect(sa, prop, url):
        seen.update(sa=sa, prop=prop, url=url)
        return {"indexStatusResult": {"verdict": verdict, "coverageState": coverage,
                                      "lastCrawlTime": "2026-01-05T10:00:00Z"}}

    monkeypatch.setattr(search_console, "inspect_url", fake_inspect)
    r = GscInspectionChecker().check("https://www.example.com/a", GSITE)
    assert (r.indexed, r.detail) == (indexed, coverage)
    assert r.last_crawl_at == datetime(2026, 1, 5, 10, tzinfo=UTC)
    assert seen == {"sa": GSITE.google_sa_email, "prop": "sc-domain:example.com",
                    "url": "https://www.example.com/a"}


def test_gsc_quota_and_errors(monkeypatch, gsc_quota):
    monkeypatch.setattr(search_console, "inspect_url",
                        lambda *a: {"indexStatusResult": {"verdict": "PASS"}})
    c = GscInspectionChecker()
    assert c.check("https://www.example.com/a", GSITE).indexed is True
    assert c.check("https://www.example.com/b", GSITE).indexed is True
    over = c.check("https://www.example.com/c", GSITE)  # quota is 2
    assert over.indexed is None and "quota" in over.detail

    def err(*a):
        raise SearchConsoleError("Search Console API error 403: no permission")

    monkeypatch.setattr(gsc_inspection, "take_quota", lambda p: True)
    monkeypatch.setattr(search_console, "inspect_url", err)
    assert c.check("https://www.example.com/a", GSITE).indexed is None
    assert c.check("https://www.example.com/a", Site(domain="x.com")).indexed is None  # not verified


def test_checker_chain(monkeypatch):
    monkeypatch.setattr(registry, "has_oauth", lambda site: False)
    monkeypatch.setattr(settings, "SERP_API_KEY", "")
    assert [c.source for c in registry.checkers_for(GSITE)] == ["gsc"]
    assert registry.checkers_for(Site(domain="x.com")) == []
    monkeypatch.setattr(settings, "SERP_API_KEY", "k")
    assert [c.source for c in registry.checkers_for(GSITE)] == ["gsc", "serper"]
    assert [c.source for c in registry.checkers_for(None)] == ["serper"]
    monkeypatch.setattr(registry, "has_oauth", lambda site: True)
    assert [c.source for c in registry.checkers_for(GSITE)] == ["gsc", "gsc_oauth", "serper"]


class StubChecker:
    def __init__(self, source, result):
        self.source, self.result = source, result

    def check(self, url, site):
        if isinstance(self.result, Exception):
            raise self.result
        return self.result


def test_check_item_falls_back_to_next_checker():
    item = _item()
    gsc_fail = StubChecker("gsc", CheckResult(None, "quota"))
    serper_ok = StubChecker("serper", CheckResult(True, "Found"))
    assert check_item(item, [gsc_fail, serper_ok]) == (CheckResult(True, "Found"), "serper")
    crash = StubChecker("gsc", RuntimeError("boom"))
    assert check_item(item, [crash, serper_ok])[1] == "serper"
    assert check_item(item, [StubChecker("gsc", CheckResult(False))])[0].indexed is False
    assert check_item(item, [])[0].indexed is None


def test_sitemap_paths_are_url_encoded(monkeypatch):
    calls = []
    monkeypatch.setattr(search_console, "_call", lambda m, url, sa, scope, **k: calls.append((m, url, scope)))
    search_console.submit_sitemap("sa@x", "https://www.example.com/", "https://www.example.com/sitemap.xml")
    method, url, scope = calls[0]
    assert method == "PUT" and scope == search_console.SCOPE_FULL
    assert url.endswith("/sites/https%3A%2F%2Fwww.example.com%2F/sitemaps/https%3A%2F%2Fwww.example.com%2Fsitemap.xml")
