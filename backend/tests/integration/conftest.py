"""Fixtures for API-level tests against a real (test) Postgres + Redis."""

from pathlib import Path

import pytest
from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, text
from sqlalchemy.engine import make_url

from app.core.config import settings
from app.core.database import SessionLocal, engine
from app.core.redis import get_redis
from app.workers.celery_app import celery_app

BACKEND = Path(__file__).resolve().parents[2]
ORIGIN = {"Origin": "http://localhost:3001"}
PASSWORD = "userpass123"


def _create_test_db() -> None:
    url = make_url(settings.DATABASE_URL)
    admin = create_engine(url.set(database="postgres"), isolation_level="AUTOCOMMIT")
    with admin.connect() as conn:
        if not conn.scalar(text("SELECT 1 FROM pg_database WHERE datname = :n"), {"n": url.database}):
            conn.execute(text(f'CREATE DATABASE "{url.database}"'))
    admin.dispose()


@pytest.fixture(scope="session", autouse=True)
def migrated_db():
    assert settings.DATABASE_URL.endswith("_test"), "refusing to run against a non-test database"
    _create_test_db()
    with engine.begin() as conn:  # fresh schema every run, then real migrations
        conn.execute(text("DROP SCHEMA public CASCADE; CREATE SCHEMA public"))
    cfg = Config(str(BACKEND / "alembic.ini"))
    cfg.set_main_option("script_location", str(BACKEND / "alembic"))
    command.upgrade(cfg, "head")
    celery_app.conf.task_always_eager = True  # .delay() runs inline
    yield


@pytest.fixture(autouse=True)
def clean_state(migrated_db):
    with engine.begin() as conn:
        tables = conn.scalars(text(
            "SELECT tablename FROM pg_tables WHERE schemaname='public' AND tablename <> 'alembic_version'"
        )).all()
        conn.execute(text(f"TRUNCATE {', '.join(tables)} RESTART IDENTITY CASCADE"))
    get_redis().flushdb()
    yield


@pytest.fixture
def outbox(monkeypatch):
    """Every email the app sends, as dicts {to, subject, text}."""
    sent: list[dict] = []

    def fake_send(to, subject, text, html=None):
        sent.append({"to": to, "subject": subject, "text": text})
        return True

    monkeypatch.setattr("app.core.email.send_email", fake_send)
    return sent


@pytest.fixture
def db():
    with SessionLocal() as s:
        yield s


def new_client() -> TestClient:
    from app.main import app

    return TestClient(app, headers=ORIGIN)


@pytest.fixture
def make_user(db):
    """make_user(email, role='user', verified=True, credits=0, **perms) -> logged-in TestClient."""
    from app.modules.users import service as users_service

    def _make(email: str, role: str = "user", verified: bool = True, credits: int = 0, **perms):
        user = users_service.create_user(db, email, PASSWORD, role=role)
        user.email_verified = verified
        user.credits = credits
        if perms:
            user.permissions = {**user.permissions, **perms}
        db.commit()
        c = new_client()
        r = c.post("/api/auth/login", json={"email": email, "password": PASSWORD})
        assert r.status_code == 200, r.text
        c.user_id = user.id
        return c

    return _make
