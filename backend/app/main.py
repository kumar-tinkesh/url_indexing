from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.db import models as _all_models  # noqa: F401  (registers every table so FKs resolve)
from app.api.router import api_router
from app.core.config import settings
from app.core.monitoring import init_sentry

init_sentry()

app = FastAPI(title=settings.APP_NAME, version="0.1.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(api_router)
