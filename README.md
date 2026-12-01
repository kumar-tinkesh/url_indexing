# URL Indexing

Submit URLs to Google (Indexing API) and Bing/Yandex (IndexNow), track whether they get indexed
(Search Console URL Inspection or Google search), and explain with AI why a page isn't indexed.
Credits-based; admins manage users, permissions and credits.

## Run (development)

```bash
cp .env.example .env        # set SECRET_KEY and ADMIN_PASSWORD
docker compose up -d --build
```

| What | URL |
|---|---|
| App (frontend) | http://localhost:3001 |
| API docs (Swagger) | http://localhost:8000/docs |
| **Mailpit** (every email the app sends) | http://localhost:8026 |
| Postgres | localhost:5433 |

Services: `backend` (API), `worker` (submissions, checks, emails), `beat` (periodic jobs),
`mailpit` (dev mail catcher), `db`, `redis`, `frontend`.

**Admin account** comes from `.env`: `ADMIN_EMAIL` / `ADMIN_PASSWORD`. It is created or synced on
every backend start (`python -m app.cli ensure-admin`). Change the password in `.env` and restart
the backend to rotate it. Extra admins: Admin → Users → Make admin, or
`docker compose exec backend python -m app.cli create-admin someone@example.com`.

## Structure

```
backend/app/
├── main.py              FastAPI app
├── cli.py               ensure-admin / create-admin
├── api/router.py        mounts every module router under /api
├── core/                config, db, security (tokens), session cookie, deps (auth), permissions,
│                        email + templates, rate limit, crypto, net (safe fetch), domains/urls
├── db/                  Base + models.py (imports all models for Alembic)
├── modules/<name>/      models.py · schemas.py · service.py · router.py
│   auth users credits sites submissions apikeys admin ai gsc
├── integrations/        google/ (service-account pool, Search Console, OAuth), indexnow, llm/
├── engines/             submit engines (google, indexnow)
├── checkers/            index checkers: gsc_inspection, gsc_oauth, serper; registry picks per URL
└── workers/             Celery tasks + beat schedule

frontend/src/
├── app/(public)/        landing, terms, privacy
├── app/(auth)/          login, signup, forgot/reset password, verify email
├── app/(app)/           logged-in pages (dashboard, submit, history, sites, settings, admin, ...)
├── components/          layout/ ui/ and feature folders
└── lib/                 api.ts (all backend calls), auth.tsx, nav.ts (sidebar), types.ts
```

## Accounts and security

- **Session**: httpOnly, SameSite=Lax cookie (`Secure` when `COOKIE_SECURE=true`). JavaScript never
  sees it. Cookie-authenticated writes must come from an origin in `CORS_ORIGINS` (CSRF guard).
- **Email verification** (`REQUIRE_EMAIL_VERIFICATION=true`): unverified users can log in but can't
  submit URLs, run AI checks or create API keys. The signup bonus is granted once, on verification.
- **Forgot password**: emailed link, valid 1 hour, single use. Changing or resetting a password logs
  out every other session (`token_version`). Admins can email a reset link from the user's page.
- **Rate limits**: failed logins 10 / 15 min per email and 30 per IP; signups 5 / hour per IP;
  reset emails 3 / hour per address.
- `BLOCK_DISPOSABLE_EMAILS=true` refuses throwaway domains (yopmail, mailinator, …) at signup.
- Users can edit their name, email notifications, password, and delete their account (Settings).

## Email

Dev: everything goes to Mailpit (`SMTP_HOST=mailpit`). Prod: set `SMTP_*` to any SMTP provider
(Brevo, Amazon SES, Gmail app password). Emails are sent by the worker with retries. Sent emails:
verify email, password reset, password changed, "index checks done" for a submission.

## Google setup

**Service accounts (submit + exact index status):**
1. Google Cloud Console: a project per service account (the Indexing API quota of 200/day is per
   project), enable **Web Search Indexing API** and **Google Search Console API**, create a service
   account, download its JSON key.
2. Put the JSON in `backend/secrets/service_accounts/` (git-ignored). No restart needed.
3. Each new site gets the least-used account; the user adds that email as **Owner** in Search
   Console and clicks Verify.

**"Connect Search Console" (OAuth, optional):** lets users use URL Inspection and sitemaps for every
property they own without adding our service account.
1. Google Cloud Console → APIs & Services → OAuth consent screen (scopes: `openid`, `email`,
   `.../auth/webmasters`) → Credentials → OAuth client ID, type **Web application**.
2. Authorized redirect URI = `GOOGLE_OAUTH_REDIRECT_URI`
   (dev `http://localhost:8000/api/gsc/callback`, prod `https://DOMAIN/api/gsc/callback`).
3. Put client id/secret in `.env`. Until Google verifies the app, only listed test users (max 100)
   can connect. The webmasters scope is "sensitive", so public use needs Google's app verification.
4. Refresh tokens are encrypted (`TOKEN_ENCRYPTION_KEY`, Fernet). Don't change that key later or
   users must reconnect.

## Index checks

Each submitted URL is checked `INDEX_CHECK_DAYS` (default 1,3,7) days after submission, in order:
1. Site verified for Google → URL Inspection via the site's service account (exact)
2. Owner connected Search Console → URL Inspection via their OAuth token (exact)
3. Fallback / everything else → Serper `site:` search if `SERP_API_KEY` is set (https://serper.dev)

Nothing available → the URL waits. When all checks of a submission are done, the owner gets an
email (if enabled in Settings). Sitemaps (list + submit) are on the site page when 1 or 2 applies.

## Public API

Users with **API access** (off by default; admin enables it) create keys on the API Keys page and
send `X-API-Key: uix_...`. Works on all user endpoints; refused on admin and key-management
endpoints. Only a hash is stored. `API_RATE_LIMIT_PER_MIN` per key. Results export:
`GET /api/submissions/{id}/export.csv`.

## AI (LLM)

Set `AZURE_OPENAI_*` in `.env`. "AI Page Check" and "Why not indexed?" measure page facts first
(status, redirects, noindex, robots.txt, canonical, words, links), then the LLM explains and
prioritises. It can't drop a rule-detected blocker. `CREDIT_COST_AI_AUDIT` per check, cached
`AI_AUDIT_CACHE_HOURS`, refunded on AI failure. Use the LLM anywhere:

```python
from app.integrations.llm import get_llm
llm = get_llm()                      # None if not configured
data = llm.json(system="Reply with JSON {...}", user="...")
```

## Production

```bash
cp .env.prod.example .env            # fill every [..]; DNS for DOMAIN must point to the server
docker compose -f docker-compose.prod.yml up -d --build
```

- **Caddy** serves everything on one domain with automatic HTTPS: `/api`, `/docs` → backend,
  `/flower` → Celery monitor (login `FLOWER_BASIC_AUTH`), rest → Next.js. Security headers on.
- Only ports 80/443 are open; Postgres/Redis are internal. Redis persists to disk.
- **Backups**: `backup` service dumps Postgres daily into `./backups/`, keeps `BACKUP_KEEP_DAYS`.
  Copy `./backups` off the server too. Restore:
  ```bash
  gunzip -c backups/urlindex-YYYYMMDD-HHMMSS.sql.gz | \
    docker compose -f docker-compose.prod.yml exec -T db psql -U urlindex -d urlindex
  ```
  (restore into an empty database.)
- **Errors**: set `SENTRY_DSN` (backend + worker).
- Updating: `git pull && docker compose -f docker-compose.prod.yml up -d --build` (migrations run on start).

## Tests

```bash
docker compose exec backend sh -c "pip install -q -r requirements-dev.txt && python -m pytest -q tests"
```

- `tests/test_*.py`: unit tests (no DB).
- `tests/integration/`: API tests against a separate `<db>_test` database (migrated with Alembic)
  and Redis DB 15; Google, IndexNow, LLM and SMTP are faked. They never touch dev data.
- CI: `.github/workflows/ci.yml` runs the backend tests with Postgres + Redis, and the frontend
  type check + production build.

## Common tasks

- **New backend module**: `app/modules/<name>/` (models, schemas, service, router) → add the router to
  `app/api/router.py`, models to `app/db/models.py`.
- **Credits**: always `credits.service.change_credits()` (row lock, never below 0, ledger entry).
- **Protect an endpoint** (`core/deps.py`): `get_current_user` (session or API key),
  `get_session_user` (session only), `get_verified_user`, `require_admin`, `require_permission(X)`.
- **Send an email**: add a template in `core/email_templates.py`, call `core.email.queue_email(...)`.
- **New submit engine / index checker / LLM provider**: subclass the base in `engines/`,
  `checkers/`, `integrations/llm/` and register it in that folder's `registry.py`.
- **Migration**:
  ```bash
  docker compose run --rm backend alembic revision --autogenerate -m "what changed"
  ```
  (applied automatically on backend start)
- **New page**: `frontend/src/app/(app)/<route>/page.tsx`, add it to `src/lib/nav.ts`.

## Admin rules

Admins can't block or demote themselves, and the last active admin can't be blocked, demoted or
deleted. Every user change is in `admin_audit_log`; credit changes are in `credit_transactions`.
