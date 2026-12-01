"""Test setup. Runs before any app module is imported.

Tests never touch the dev database or real outside services:
- DATABASE_URL -> <same server>/<db>_test  (created + migrated with Alembic once per run)
- REDIS_URL    -> Redis DB 15 (flushed before each integration test)
- SMTP, SERP, LLM, Google OAuth: disabled or replaced with fakes in fixtures
"""

import os

_db = os.environ.get("DATABASE_URL", "postgresql+psycopg://urlindex:urlindex@localhost:5432/urlindex")
if not _db.rstrip("/").endswith("_test"):
    _db = _db.rstrip("/") + "_test"
_redis = os.environ.get("REDIS_URL", "redis://localhost:6379/0").rsplit("/", 1)[0] + "/15"

os.environ.update({
    "DATABASE_URL": _db,
    "REDIS_URL": _redis,
    "SMTP_HOST": "",
    "SERP_API_KEY": "",
    "AZURE_OPENAI_API_KEY": "",
    "GOOGLE_OAUTH_CLIENT_ID": "",
    "GOOGLE_OAUTH_CLIENT_SECRET": "",
    "ADMIN_EMAIL": "",
    "ADMIN_PASSWORD": "",
    "REQUIRE_EMAIL_VERIFICATION": "true",
    "SIGNUP_BONUS_CREDITS": "10",
    "CORS_ORIGINS": "http://localhost:3001",
    "GOOGLE_SERVICE_ACCOUNTS_DIR": "/nonexistent-test-dir",
})
