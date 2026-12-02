from celery import Celery

from app.db import models as _all_models  # noqa: F401  (registers every table so FKs resolve)
from app.core.config import settings
from app.core.monitoring import init_sentry

init_sentry()

celery_app = Celery(
    "url_indexing",
    broker=settings.REDIS_URL,
    backend=settings.REDIS_URL,
    include=["app.workers.tasks"],
)
celery_app.conf.update(
    task_acks_late=True,
    worker_prefetch_multiplier=1,
    timezone="UTC",
    # If Redis is down, fail fast in the API request instead of hanging.
    task_publish_retry_policy={"max_retries": 2, "interval_start": 0, "interval_step": 0.5},
    # Periodic jobs, run by the `beat` service in docker-compose.
    beat_schedule={
        "index-checks": {"task": "app.workers.tasks.run_index_checks", "schedule": 300.0},
        "requeue-stuck": {"task": "app.workers.tasks.requeue_stuck_submissions", "schedule": 600.0},
        "auto-index-sync": {"task": "app.workers.tasks.sync_due_sitemaps", "schedule": 900.0},
    },
)
