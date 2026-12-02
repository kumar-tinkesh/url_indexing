from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    APP_NAME: str = "URL Indexing"
    SECRET_KEY: str = "change-me"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60 * 24 * 7  # 7 days
    FRONTEND_URL: str = "http://localhost:3001"  # used in email links and OAuth redirects
    # Public address of this API, used in deploy-webhook URLs shown to users.
    PUBLIC_API_URL: str = "http://localhost:8001"

    # Session cookie (httpOnly). Set COOKIE_SECURE=true when served over HTTPS.
    SESSION_COOKIE_NAME: str = "uix_session"
    COOKIE_SECURE: bool = False

    # Accounts
    REQUIRE_EMAIL_VERIFICATION: bool = True  # unverified users can't submit / use AI / create keys
    BLOCK_DISPOSABLE_EMAILS: bool = False
    ADMIN_EMAIL: str = ""  # admin account kept in sync with these on every backend start
    ADMIN_PASSWORD: str = ""

    # Email (dev: Mailpit catches everything; prod: any SMTP like Brevo / SES / Gmail)
    SMTP_HOST: str = ""  # empty = emails are only logged
    SMTP_PORT: int = 1025
    SMTP_USER: str = ""
    SMTP_PASSWORD: str = ""
    SMTP_STARTTLS: bool = False
    SMTP_SSL: bool = False
    EMAIL_FROM: str = "URL Indexing <no-reply@example.com>"

    # Google OAuth ("Connect Search Console"). Empty client id = feature hidden.
    GOOGLE_OAUTH_CLIENT_ID: str = ""
    GOOGLE_OAUTH_CLIENT_SECRET: str = ""
    GOOGLE_OAUTH_REDIRECT_URI: str = "http://localhost:8000/api/gsc/callback"
    TOKEN_ENCRYPTION_KEY: str = ""  # Fernet key for stored OAuth tokens; empty = derived from SECRET_KEY

    # Monitoring
    SENTRY_DSN: str = ""
    CORS_ORIGINS: str = "http://localhost:3001"

    DATABASE_URL: str = "postgresql+psycopg://urlindex:urlindex@localhost:5432/urlindex"
    REDIS_URL: str = "redis://localhost:6379/0"

    SIGNUP_BONUS_CREDITS: int = 10

    # Public API (API keys)
    API_RATE_LIMIT_PER_MIN: int = 60
    MAX_API_KEYS_PER_USER: int = 10
    MAX_SITES_PER_USER: int = 50

    # Credits charged per URL, by engine
    CREDIT_COST_GOOGLE: int = 1
    CREDIT_COST_INDEXNOW: int = 1

    # Google Indexing API default quota is 200 publish requests/day per Cloud project.
    GOOGLE_DAILY_QUOTA_PER_ACCOUNT: int = 200
    # Search Console URL Inspection quota: 2,000/day per property.
    GSC_INSPECTIONS_PER_DAY: int = 2000

    GOOGLE_SERVICE_ACCOUNTS_DIR: str = "/app/secrets/service_accounts"
    # Index checking via a SERP API ("site:" search). Empty key = checks paused.
    SERP_PROVIDER: str = "serper"
    SERP_API_KEY: str = ""
    INDEX_CHECK_DAYS: str = "1,3,7"  # days after submission to check
    INDEX_CHECK_BATCH: int = 200  # max URLs per checker run (runs every 5 min)

    # LLM (AI features). Provider is picked in integrations/llm/registry.py.
    LLM_PROVIDER: str = "azure"
    AZURE_OPENAI_API_KEY: str = ""
    AZURE_OPENAI_ENDPOINT: str = ""
    AZURE_OPENAI_API_VERSION: str = "2025-01-01-preview"
    AZURE_OPENAI_DEPLOYMENT: str = ""
    LLM_TIMEOUT_SECONDS: int = 60

    # Auto-indexing: read each site's sitemap on a schedule, submit new / changed URLs.
    AUTO_INDEX_SYNC_HOURS: int = 6  # how often a site's sitemap is re-read
    AUTO_INDEX_MAX_PER_SYNC: int = 100  # URLs submitted per sync; the rest wait for the next one
    AUTO_INDEX_MAX_SITEMAP_BYTES: int = 10_000_000
    AUTO_INDEX_MAX_CHILD_SITEMAPS: int = 20  # for sitemap index files
    AUTO_INDEX_MAX_URLS: int = 50_000  # per site
    AUTO_INDEX_SYNC_COOLDOWN_SECONDS: int = 60  # "Sync now" / deploy webhook

    CREDIT_COST_AI_AUDIT: int = 1
    AI_AUDIT_CACHE_HOURS: int = 6  # same URL re-checked within this window -> cached, free

    @property
    def cors_origins_list(self) -> list[str]:
        return [o.strip() for o in self.CORS_ORIGINS.split(",") if o.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
