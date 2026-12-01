"""Connect Search Console via OAuth (Google endpoints mocked)."""

from urllib.parse import parse_qs, urlsplit

import pytest

from app.core.config import settings
from app.integrations.google import oauth, search_console
from app.modules.gsc import service as gsc_service
from app.modules.gsc.models import GscConnection
from app.modules.sites.models import Site
from tests.integration.conftest import new_client


@pytest.fixture
def google(monkeypatch):
    """Fake Google: OAuth token endpoints + Search Console API."""
    monkeypatch.setattr(settings, "GOOGLE_OAUTH_CLIENT_ID", "cid.apps.googleusercontent.com")
    monkeypatch.setattr(settings, "GOOGLE_OAUTH_CLIENT_SECRET", "secret")
    state = {"refresh_ok": True, "inspected": [], "submitted": []}

    monkeypatch.setattr(oauth, "exchange_code", lambda code: {
        "access_token": "at-1", "refresh_token": "rt-secret", "expires_in": 3600,
        "scope": "openid email https://www.googleapis.com/auth/webmasters"})
    monkeypatch.setattr(oauth, "user_email", lambda at: "owner@gmail.com")
    monkeypatch.setattr(oauth, "revoke", lambda t: state.setdefault("revoked", t))

    def refresh(rt):
        assert rt == "rt-secret"
        if not state["refresh_ok"]:
            raise oauth.OAuthError("invalid_grant", revoked=True)
        return {"access_token": "at-2", "expires_in": 3600}

    monkeypatch.setattr(oauth, "refresh", refresh)
    monkeypatch.setattr(search_console, "list_properties", lambda auth: [
        {"siteUrl": "sc-domain:mine.example", "permissionLevel": "siteOwner"}])

    def inspect(auth, prop, url):
        state["inspected"].append((auth.token, prop, url))
        return {"indexStatusResult": {"verdict": "NEUTRAL", "coverageState": "Discovered - currently not indexed"}}

    monkeypatch.setattr(search_console, "inspect_url", inspect)
    monkeypatch.setattr(search_console, "list_sitemaps", lambda auth, prop: [{"path": "https://mine.example/sitemap.xml"}])
    monkeypatch.setattr(search_console, "submit_sitemap", lambda auth, prop, url: state["submitted"].append((prop, url)))
    return state


def _connect(c) -> None:
    url = c.post("/api/gsc/connect").json()["auth_url"]
    qs = parse_qs(urlsplit(url).query)
    assert qs["access_type"] == ["offline"] and "webmasters" in qs["scope"][0]
    r = new_client().get("/api/gsc/callback", params={"state": qs["state"][0], "code": "abc"}, follow_redirects=False)
    assert r.status_code == 303 and r.headers["location"].endswith("/integrations?gsc=connected")


def test_not_configured(make_user):
    c = make_user("u@example.com")
    assert c.get("/api/gsc/status").json()["configured"] is False
    assert c.post("/api/gsc/connect").status_code == 503


def test_connect_check_sitemaps_disconnect(make_user, db, google):
    c = make_user("u@example.com")
    _connect(c)
    st = c.get("/api/gsc/status").json()
    assert (st["connected"], st["google_email"]) == (True, "owner@gmail.com")

    conn = db.query(GscConnection).one()
    assert "rt-secret" not in conn.refresh_token_enc  # stored encrypted

    assert c.get("/api/gsc/properties").json() == [{"site_url": "sc-domain:mine.example", "permission": "siteOwner"}]

    # site NOT verified via service account -> OAuth checker is used
    site = Site(user_id=c.user_id, domain="www.mine.example")
    db.add(site)
    db.commit()
    from app.checkers.registry import checkers_for

    chain = checkers_for(site)
    assert [x.source for x in chain] == ["gsc_oauth"]
    result = chain[0].check("https://www.mine.example/p", site)
    assert (result.indexed, result.detail) == (False, "Discovered - currently not indexed")
    assert google["inspected"][-1] == ("at-1", "sc-domain:mine.example", "https://www.mine.example/p")

    # sitemaps through the user's connection
    r = c.post(f"/api/sites/{site.id}/sitemaps", json={"url": "https://www.mine.example/sitemap.xml"})
    assert r.status_code == 200 and google["submitted"] == [("sc-domain:mine.example", "https://www.mine.example/sitemap.xml")]

    assert c.delete("/api/gsc").status_code == 204
    assert google["revoked"] == "rt-secret"
    assert c.get("/api/gsc/status").json()["connected"] is False


def test_state_is_single_use_and_user_bound(make_user, google):
    c = make_user("u@example.com")
    url = c.post("/api/gsc/connect").json()["auth_url"]
    s = parse_qs(urlsplit(url).query)["state"][0]
    new_client().get("/api/gsc/callback", params={"state": s, "code": "x"}, follow_redirects=False)
    r = new_client().get("/api/gsc/callback", params={"state": s, "code": "x"}, follow_redirects=False)
    assert "gsc=error" in r.headers["location"]
    r = new_client().get("/api/gsc/callback", params={"state": "forged", "code": "x"}, follow_redirects=False)
    assert "gsc=error" in r.headers["location"]
    r = new_client().get("/api/gsc/callback", params={"error": "access_denied"}, follow_redirects=False)
    assert "cancelled" in r.headers["location"]


def test_revoked_access_is_detected(make_user, db, google):
    c = make_user("u@example.com")
    _connect(c)
    from app.core.redis import get_redis

    get_redis().delete(f"gsc_at:{c.user_id}")  # force a refresh
    google["refresh_ok"] = False
    assert gsc_service.bearer(db, c.user_id) is None
    st = c.get("/api/gsc/status").json()
    assert "Reconnect" in st["last_error"]
