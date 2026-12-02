"""Sites -> submissions -> index checks -> notification, plus admin, API keys, AI, CSV."""

from datetime import UTC, datetime, timedelta

import pytest

from app.checkers.base import CheckResult
from app.engines.base import SubmitResult
from app.engines.registry import ENGINES
from app.modules.sites.models import Site
from app.modules.submissions import index_checks
from app.modules.submissions.models import UrlItem


@pytest.fixture
def fake_indexnow(monkeypatch):
    """IndexNow engine that accepts URLs ending in 'ok' and fails the rest."""
    def submit(site, urls):
        return [SubmitResult(u, u.endswith("ok"), None if u.endswith("ok") else "fake failure") for u in urls]

    monkeypatch.setattr(ENGINES["indexnow"], "submit", submit)


def _verified_site(db, user_id: int, domain: str) -> Site:
    site = Site(user_id=user_id, domain=domain, indexnow_key="k" * 32, indexnow_verified=True)
    db.add(site)
    db.commit()
    return site


def test_submit_refund_csv_and_checks(make_user, db, fake_indexnow, outbox):
    c = make_user("s@example.com", credits=5)
    site = _verified_site(db, c.user_id, "www.site.example")
    r = c.post("/api/submissions", json={"engine": "indexnow", "urls": [
        "https://www.site.example/a-ok", "https://www.site.example/b-bad",
        "https://other.example/x", "not a url"]})
    assert r.status_code == 201
    body = r.json()
    assert body["submission"]["total_urls"] == 2 and len(body["rejected"]) == 2
    sid = body["submission"]["id"]

    detail = c.get(f"/api/submissions/{sid}").json()  # processed inline (eager celery)
    assert (detail["status"], detail["submitted_count"], detail["failed_count"]) == ("done", 1, 1)
    assert detail["credits_refunded"] == 1
    assert c.get("/api/credits/balance").json()["credits"] == 4  # 5 - 2 + 1 refund

    csv_text = c.get(f"/api/submissions/{sid}/export.csv").text
    assert csv_text.splitlines()[0].startswith("url,submit_status")
    assert "fake failure" in csv_text

    # index checks: make the URL due, run with a fake checker
    db.query(UrlItem).filter(UrlItem.submit_status == "submitted").update(
        {"next_check_at": datetime.now(UTC) - timedelta(minutes=1)})
    db.commit()

    class Fake:
        source = "fake"

        def check(self, url, site):
            return CheckResult(True, "Submitted and indexed")

    assert index_checks.run_due_checks(db, pick=lambda s: [Fake()]) == 1
    detail = c.get(f"/api/submissions/{sid}").json()
    assert detail["indexed_count"] == 1
    assert any("1 of 1 URLs indexed" in m["subject"] for m in outbox)  # completion email
    assert index_checks.notify_if_complete(db, sid) is False  # only once


def test_admin_controls(make_user):
    admin = make_user("admin@example.com", role="admin")
    user = make_user("u@example.com")
    uid = user.user_id
    assert admin.patch(f"/api/admin/users/{uid}", json={"is_active": False}).status_code == 200
    assert user.get("/api/users/me").status_code == 403
    admin.patch(f"/api/admin/users/{uid}", json={"is_active": True, "permissions": {"bing_submit": False}})
    engines = {e["name"]: e["allowed"] for e in user.get("/api/submissions/engines").json()}
    assert engines["indexnow"] is False
    r = admin.post(f"/api/admin/users/{uid}/credits", json={"action": "set", "amount": 42})
    assert r.json()["credits"] == 42
    assert admin.patch(f"/api/admin/users/{admin.user_id}", json={"is_active": False}).status_code == 400
    audit = admin.get(f"/api/admin/users/{uid}/audit").json()
    assert audit["total"] == 2
    ov = admin.get("/api/admin/overview").json()
    assert ov["users_total"] == 2
    assert user.get("/api/admin/overview").status_code == 403


def test_admin_marks_verified_grants_bonus_once(make_user):
    admin = make_user("admin@example.com", role="admin")
    user = make_user("u@example.com", verified=False)
    r = admin.patch(f"/api/admin/users/{user.user_id}", json={"email_verified": True})
    assert (r.json()["email_verified"], r.json()["credits"]) == (True, 10)


def test_api_keys(make_user):
    c = make_user("k@example.com", api_access=True)
    created = c.post("/api/apikeys", json={"name": "script"}).json()
    key = created["key"]
    from tests.integration.conftest import new_client

    api = new_client()
    assert api.get("/api/users/me", headers={"X-API-Key": key}).status_code == 200
    assert api.post("/api/apikeys", json={"name": "x"}, headers={"X-API-Key": key}).status_code == 403
    c.delete(f"/api/apikeys/{created['id']}")
    assert api.get("/api/users/me", headers={"X-API-Key": key}).status_code == 401


def test_ai_page_check(make_user, db, monkeypatch):
    from app.integrations.llm.base import LLMClient
    from app.modules.ai import page_facts, service

    class FakeLLM(LLMClient):
        name = "fake"

        def chat(self, messages, **kw):
            return '{"summary":"Fine","issues":[],"next_steps":["Wait"]}'

    monkeypatch.setattr(service, "get_llm", lambda: FakeLLM())
    monkeypatch.setattr(page_facts, "collect", lambda url: {"url": url, "status": 200, "issues": []})
    c = make_user("ai@example.com", credits=2)
    assert c.post("/api/ai/page-check", json={"url": "https://nosite.example/"}).status_code == 422
    _verified_site(db, c.user_id, "mine.example")
    r = c.post("/api/ai/page-check", json={"url": "https://mine.example/p"})
    assert r.status_code == 200 and r.json()["source"] == "llm" and r.json()["credits_charged"] == 1
    r = c.post("/api/ai/page-check", json={"url": "https://mine.example/p"})
    assert r.json()["cached"] is True and r.json()["credits_charged"] == 0
    assert c.get("/api/credits/balance").json()["credits"] == 1


def test_diagnosis_cache_respects_google_status(make_user, db, monkeypatch):
    """Regression: a page-check result (no Google status) must not be reused for
    'Why not indexed?', and a diagnosis must be redone once Google's status changes."""
    from app.integrations.llm.base import LLMClient
    from app.modules.ai import page_facts, service
    from app.modules.submissions.models import Submission

    calls = []

    class FakeLLM(LLMClient):
        name = "fake"

        def chat(self, messages, **kw):
            calls.append(1)
            return '{"summary":"s","issues":[],"next_steps":[]}'

    monkeypatch.setattr(service, "get_llm", lambda: FakeLLM())
    monkeypatch.setattr(page_facts, "collect", lambda url: {"url": url, "status": 200, "issues": []})
    c = make_user("d@example.com", credits=10)
    site = _verified_site(db, c.user_id, "mine.example")
    url = "https://mine.example/p"
    sub = Submission(user_id=c.user_id, site_id=site.id, engine="indexnow", status="done", total_urls=1,
                     urls=[UrlItem(url=url, site_id=site.id, submit_status="submitted",
                                   index_status="not_indexed", index_detail="Discovered - currently not indexed")])
    db.add(sub)
    db.commit()
    item_id = sub.urls[0].id

    assert c.post("/api/ai/page-check", json={"url": url}).json()["cached"] is False      # LLM call 1
    r = c.post(f"/api/ai/diagnose/{item_id}").json()
    assert r["cached"] is False and r["google"]["index_detail"].startswith("Discovered")  # call 2, not the page-check result
    assert c.post(f"/api/ai/diagnose/{item_id}").json()["cached"] is True                 # same status: reuse

    db.query(UrlItem).filter(UrlItem.id == item_id).update(
        {"index_status": "indexed", "index_detail": "Submitted and indexed"})
    db.commit()
    r = c.post(f"/api/ai/diagnose/{item_id}").json()
    assert r["cached"] is False and r["google"]["index_detail"] == "Submitted and indexed"  # call 3
    assert len(calls) == 3
