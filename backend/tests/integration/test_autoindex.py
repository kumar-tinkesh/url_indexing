"""Auto-indexing: sitemap sync -> IndexNow submission -> index check -> timeline."""

from datetime import UTC, datetime, timedelta

import pytest

from app.checkers.base import CheckResult
from app.engines.base import SubmitResult
from app.engines.registry import ENGINES
from app.modules.activity.models import UrlEvent
from app.modules.autoindex import service as autoindex
from app.modules.autoindex import sitemap
from app.modules.autoindex.models import TrackedUrl
from app.modules.sites.models import Site
from app.modules.submissions import index_checks
from app.modules.submissions.models import UrlItem

DOMAIN = "www.site.example"
SITEMAP = f"https://{DOMAIN}/sitemap.xml"


def _urlset(pages: dict[str, str | None]) -> str:
    rows = "".join(
        f"<url><loc>https://{DOMAIN}{p}</loc>{f'<lastmod>{m}</lastmod>' if m else ''}</url>"
        for p, m in pages.items()
    )
    return f'<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">{rows}</urlset>'


@pytest.fixture
def fake_web(monkeypatch):
    """Sitemap served from a dict; IndexNow accepts everything."""
    state = {"xml": _urlset({"/": "2026-12-01", "/a": None})}
    monkeypatch.setattr(sitemap, "_fetch", lambda url: state["xml"])
    sent: list[list[str]] = []

    def submit(site, urls):
        sent.append(list(urls))
        return [SubmitResult(u, True) for u in urls]

    monkeypatch.setattr(ENGINES["indexnow"], "submit", submit)
    state["sent"] = sent
    return state


def _site(db, user_id: int, **kw) -> Site:
    site = Site(user_id=user_id, domain=DOMAIN, indexnow_key="k" * 32, indexnow_verified=True, **kw)
    db.add(site)
    db.commit()
    return site


def _fresh_site(db, site_id: int) -> Site:
    db.expire_all()  # the API / worker wrote through other sessions
    return db.get(Site, site_id)


def _events(db, url=None):
    db.expire_all()
    q = db.query(UrlEvent).order_by(UrlEvent.id)
    if url:
        q = q.filter(UrlEvent.url == url)
    return [(e.kind, e.level) for e in q]


def test_enable_sync_submit_and_timeline(make_user, db, fake_web):
    c = make_user("a@example.com", credits=10)
    site = _site(db, c.user_id)

    r = c.put(f"/api/sites/{site.id}/autoindex", json={"enabled": True, "gsc_sitemap": False})
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["enabled"] and body["sitemap_url"] == SITEMAP
    assert body["hook_url"].endswith(f"/api/hooks/sitemap-sync/{_fresh_site(db, site.id).sync_hook_token}")
    # enabling ran the first sync inline (eager celery): 2 URLs found and sent
    assert fake_web["sent"] == [[f"https://{DOMAIN}/", f"https://{DOMAIN}/a"]]
    body = c.get(f"/api/sites/{site.id}/autoindex").json()
    assert (body["tracked"], body["pending"], body["submitted"], body["last_sync_found"]) == (2, 0, 2, 2)
    assert c.get("/api/credits/balance").json()["credits"] == 8

    page = f"https://{DOMAIN}/a"
    assert _events(db, page) == [("discovered", "info"), ("submitted", "success")]

    # nothing changed -> scheduled sync submits nothing and stays quiet
    n_events = db.query(UrlEvent).count()
    autoindex.sync_site(db, site.id, "schedule")
    assert len(fake_web["sent"]) == 1
    assert db.query(UrlEvent).count() == n_events

    # new page + lastmod change -> both submitted
    fake_web["xml"] = _urlset({"/": "2026-12-02", "/a": None, "/b": None})
    s = autoindex.sync_site(db, site.id, "schedule")
    assert (s.new, s.changed, s.submitted) == (1, 1, 2)
    assert sorted(fake_web["sent"][-1]) == [f"https://{DOMAIN}/", f"https://{DOMAIN}/b"]
    assert ("updated", "info") in _events(db, f"https://{DOMAIN}/")

    # index check result lands on the timeline
    db.query(UrlItem).filter(UrlItem.url == page).update(
        {"next_check_at": datetime.now(UTC) - timedelta(minutes=1)})
    db.commit()

    class Fake:
        source = "gsc"

        def check(self, url, site):
            return CheckResult(True, "Submitted and indexed")

    index_checks.run_due_checks(db, pick=lambda s: [Fake()])
    detail = c.get("/api/activity/url", params={"url": page}).json()
    assert detail["index_status"] == "indexed"
    assert detail["tracked"]["in_sitemap"] is True
    assert [e["kind"] for e in detail["events"]] == ["discovered", "submitted", "index_check"]
    assert detail["events"][-1]["ref_url"].startswith("https://www.google.com/search?q=site%3A")
    assert detail["links"]["bing_search"].startswith("https://www.bing.com/search")

    tracked = c.get(f"/api/sites/{site.id}/tracked-urls").json()
    assert tracked["total"] == 3
    assert {t["url"]: t["index_status"] for t in tracked["items"]}[page] == "indexed"

    feed = c.get("/api/activity", params={"site_id": site.id, "limit": 2}).json()
    assert len(feed["items"]) == 2 and feed["next_before_id"]


def test_skip_existing_and_no_credits(make_user, db, fake_web):
    c = make_user("b@example.com", credits=0)
    site = _site(db, c.user_id)
    c.put(f"/api/sites/{site.id}/autoindex",
          json={"enabled": True, "skip_existing": True, "gsc_sitemap": False})
    assert fake_web["sent"] == []  # first sync only records the baseline
    assert db.query(TrackedUrl).filter(TrackedUrl.pending_submit.is_(True)).count() == 0

    fake_web["xml"] = _urlset({"/": "2026-12-01", "/a": None, "/new": None})
    s = autoindex.sync_site(db, site.id, "manual")
    assert s.new == 1 and s.submitted == 0 and s.pending == 1  # no credits: stays pending
    assert ("skipped", "error") in _events(db)

    from app.modules.users.models import User

    db.get(User, _fresh_site(db, site.id).user_id).credits = 5
    db.commit()
    s = autoindex.sync_site(db, site.id, "manual")
    assert s.submitted == 1 and s.pending == 0
    assert fake_web["sent"] == [[f"https://{DOMAIN}/new"]]


def test_unverified_indexnow_and_hook(make_user, db, fake_web):
    c = make_user("c@example.com", credits=5)
    site = _site(db, c.user_id)
    site.indexnow_verified = False
    db.commit()
    db.expire_all()
    c.put(f"/api/sites/{site.id}/autoindex", json={"enabled": True, "gsc_sitemap": False})
    assert fake_web["sent"] == []
    assert _events(db, f"https://{DOMAIN}/a")[-1] == ("skipped", "warning")

    token = _fresh_site(db, site.id).sync_hook_token
    anon = c.__class__(c.app)  # no session cookie
    assert anon.post("/api/hooks/sitemap-sync/wrong").status_code == 404
    r = anon.post(f"/api/hooks/sitemap-sync/{token}")
    assert r.status_code == 202 and r.json()["queued"] is False  # cooldown from enabling

    assert c.put(f"/api/sites/{site.id}/autoindex",
                 json={"enabled": True, "sitemap_url": "https://other.example/s.xml"}).status_code == 422


def test_sitemap_error_is_shown(make_user, db, monkeypatch):
    c = make_user("d@example.com", credits=5)
    site = _site(db, c.user_id)

    def boom(url):
        raise sitemap.SitemapFetchError(f"{url} returned HTTP 404")

    monkeypatch.setattr(sitemap, "_fetch", boom)
    c.put(f"/api/sites/{site.id}/autoindex", json={"enabled": True})
    body = c.get(f"/api/sites/{site.id}/autoindex").json()
    assert "404" in body["last_sync_error"]
    feed = c.get("/api/activity", params={"site_id": site.id}).json()["items"]
    assert feed[0]["level"] == "error" and feed[0]["ref_url"] == SITEMAP
