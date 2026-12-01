"""Optional error tracking. Set SENTRY_DSN to turn it on (backend API + Celery worker)."""

from app.core.config import settings


def init_sentry() -> None:
    if not settings.SENTRY_DSN:
        return
    import sentry_sdk

    sentry_sdk.init(dsn=settings.SENTRY_DSN, traces_sample_rate=0.1, send_default_pii=False)
