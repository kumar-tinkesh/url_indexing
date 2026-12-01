"""Unit tests for URL validation, engine rules and the Google quota counter."""

import pytest

from app.core.config import settings
from app.core.urls import InvalidURL, normalize_url
from app.engines import google_indexing
from app.engines.google_indexing import GoogleIndexingEngine
from app.engines.indexnow import IndexNowEngine
from app.integrations.google.search_console import property_covers_url
from app.modules.sites.models import Site


@pytest.mark.parametrize(
    "raw, expected",
    [
        ("https://Example.com/Path?q=1#frag", "https://example.com/Path?q=1"),
        ("  http://example.com  ", "http://example.com/"),
        ("HTTPS://WWW.EXAMPLE.COM:8443/a", "https://www.example.com:8443/a"),
    ],
)
def test_normalize_url_ok(raw, expected):
    assert normalize_url(raw) == expected


@pytest.mark.parametrize(
    "raw",
    ["example.com/page", "ftp://example.com/x", "https://localhost/x", "https://10.0.0.1/",
     "https://user:pw@example.com/", "https://example.com:99999/", "https://" + "a" * 3000 + ".com"],
)
def test_normalize_url_rejects(raw):
    with pytest.raises(InvalidURL):
        normalize_url(raw)


def test_property_covers_url():
    assert property_covers_url("sc-domain:example.com", "http://blog.example.com/x")
    assert property_covers_url("https://www.example.com/", "https://www.example.com/a/b")
    assert not property_covers_url("https://www.example.com/", "http://www.example.com/a")
    assert property_covers_url("https://www.example.com/blog/", "https://www.example.com/blog/p1")
    assert not property_covers_url("https://www.example.com/blog/", "https://www.example.com/shop/")


def _site(**kw) -> Site:
    base = dict(
        domain="www.example.com", google_verified=True, google_property="sc-domain:example.com",
        google_sa_email="sa@x.iam.gserviceaccount.com", indexnow_verified=True, indexnow_key="k" * 32,
    )
    return Site(**{**base, **kw})


def test_google_can_submit():
    eng = GoogleIndexingEngine()
    assert eng.can_submit(_site(), "https://www.example.com/a") is None
    assert "not verified" in eng.can_submit(_site(google_verified=False), "https://www.example.com/a")
    s = _site(google_property="https://www.example.com/blog/")
    assert "Outside" in eng.can_submit(s, "https://www.example.com/shop")


def test_indexnow_can_submit():
    eng = IndexNowEngine()
    assert eng.can_submit(_site(), "https://www.example.com/a") is None
    assert "not verified" in eng.can_submit(_site(indexnow_verified=False), "https://www.example.com/")


def test_google_quota_counter(monkeypatch):
    monkeypatch.setattr(settings, "GOOGLE_DAILY_QUOTA_PER_ACCOUNT", 3)
    email = "quota-test@unit.test"
    r = google_indexing.get_redis()
    r.delete(google_indexing._quota_key(email))
    try:
        assert [google_indexing.take_quota(email) for _ in range(5)] == [True, True, True, False, False]
        r.delete(google_indexing._quota_key(email))
        google_indexing.mark_quota_exhausted(email)
        assert google_indexing.take_quota(email) is False
    finally:
        r.delete(google_indexing._quota_key(email))
