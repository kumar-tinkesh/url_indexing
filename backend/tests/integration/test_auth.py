import re

from tests.integration.conftest import ORIGIN, PASSWORD, new_client


def _token(mail: dict) -> str:
    return re.search(r"token=(\S+)", mail["text"]).group(1)


def test_signup_verify_and_bonus(outbox):
    c = new_client()
    r = c.post("/api/auth/signup", json={"email": "New@Example.com", "password": PASSWORD})
    assert r.status_code == 201
    assert "access_token" not in r.json()  # session only in httpOnly cookie
    assert "httponly" in r.headers["set-cookie"].lower()
    u = r.json()["user"]
    assert (u["email"], u["email_verified"], u["credits"]) == ("new@example.com", False, 0)

    # unverified: can't submit
    assert c.post("/api/submissions", json={"engine": "indexnow", "urls": ["https://a.com/"]}).status_code == 403

    token = _token(outbox[-1])
    r = c.post("/api/auth/verify-email", json={"token": token})
    assert r.json()["user"]["email_verified"] is True and r.json()["user"]["credits"] == 10
    r = c.post("/api/auth/verify-email", json={"token": token})  # same link again
    assert r.json()["user"]["credits"] == 10  # bonus only once


def test_duplicate_and_disposable(outbox, monkeypatch):
    from app.core.config import settings

    c = new_client()
    assert c.post("/api/auth/signup", json={"email": "a@example.com", "password": PASSWORD}).status_code == 201
    assert new_client().post("/api/auth/signup", json={"email": "A@example.com", "password": PASSWORD}).status_code == 409
    monkeypatch.setattr(settings, "BLOCK_DISPOSABLE_EMAILS", True)
    r = new_client().post("/api/auth/signup", json={"email": "x@yopmail.com", "password": PASSWORD})
    assert r.status_code == 422


def test_password_reset_invalidates_old_sessions(make_user, outbox):
    old = make_user("u@example.com")
    assert old.get("/api/users/me").status_code == 200
    assert new_client().post("/api/auth/forgot-password", json={"email": "nobody@example.com"}).status_code == 200
    assert len(outbox) == 0  # no email for unknown address, same response
    new_client().post("/api/auth/forgot-password", json={"email": "u@example.com"})
    token = _token(outbox[-1])

    fresh = new_client()
    assert fresh.post("/api/auth/reset-password", json={"token": token, "new_password": "brandnew123"}).status_code == 200
    assert fresh.get("/api/users/me").status_code == 200
    assert old.get("/api/users/me").status_code == 401  # old session logged out
    assert new_client().post("/api/auth/reset-password", json={"token": token, "new_password": "again12345"}).status_code == 400
    assert any("password was changed" in m["subject"] for m in outbox)


def test_login_rate_limit_and_logout(make_user):
    c = make_user("r@example.com")
    codes = [new_client().post("/api/auth/login", json={"email": "r@example.com", "password": "wrong-pass1"}).status_code
             for _ in range(12)]
    assert codes.count(401) == 10 and codes[-1] == 429
    assert c.post("/api/auth/logout").status_code == 200
    assert c.get("/api/users/me").status_code == 401


def test_csrf_origin_check(make_user):
    c = make_user("c@example.com")
    r = c.patch("/api/users/me", json={"full_name": "X"}, headers={"Origin": "https://evil.example"})
    assert r.status_code == 403
    assert c.patch("/api/users/me", json={"full_name": "X"}, headers=ORIGIN).status_code == 200


def test_profile_password_and_delete(make_user, outbox):
    c = make_user("p@example.com")
    r = c.patch("/api/users/me", json={"full_name": "  Pat ", "email_notifications": False})
    assert (r.json()["full_name"], r.json()["email_notifications"]) == ("Pat", False)
    assert c.post("/api/users/me/password", json={"current_password": "nope", "new_password": "newpass123"}).status_code == 400
    assert c.post("/api/users/me/password", json={"current_password": PASSWORD, "new_password": "newpass123"}).status_code == 200
    assert c.get("/api/users/me").status_code == 200  # this session renewed
    assert c.request("DELETE", "/api/users/me", json={"password": "newpass123"}).status_code == 204
    assert new_client().post("/api/auth/login", json={"email": "p@example.com", "password": "newpass123"}).status_code == 401


def test_last_admin_cannot_delete_self(make_user):
    a = make_user("admin@example.com", role="admin")
    assert a.request("DELETE", "/api/users/me", json={"password": PASSWORD}).status_code == 400


def test_ensure_admin_from_env(db, monkeypatch):
    from app import cli
    from app.core.config import settings
    from app.modules.users.service import get_by_email

    monkeypatch.setattr(settings, "ADMIN_EMAIL", "boss@example.com")
    monkeypatch.setattr(settings, "ADMIN_PASSWORD", "boss-password-1")
    cli.ensure_admin()
    cli.ensure_admin()  # idempotent
    db.expire_all()
    u = get_by_email(db, "boss@example.com")
    assert (u.role, u.email_verified, u.token_version) == ("admin", True, 0)
    r = new_client().post("/api/auth/login", json={"email": "boss@example.com", "password": "boss-password-1"})
    assert r.status_code == 200
