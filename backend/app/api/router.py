"""Collects every module router under /api. New module? Add it to MODULE_ROUTERS."""

from fastapi import APIRouter, Depends
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.modules.activity.router import router as activity_router
from app.modules.admin.router import router as admin_router
from app.modules.ai.router import router as ai_router
from app.modules.apikeys.router import router as apikeys_router
from app.modules.auth.router import router as auth_router
from app.modules.autoindex.router import router as autoindex_router
from app.modules.credits.router import router as credits_router
from app.modules.gsc.router import router as gsc_router
from app.modules.sites.router import router as sites_router
from app.modules.submissions.router import router as submissions_router
from app.modules.users.router import router as users_router

MODULE_ROUTERS = [
    auth_router,
    users_router,
    credits_router,
    sites_router,
    submissions_router,
    apikeys_router,
    admin_router,
    ai_router,
    gsc_router,
    autoindex_router,
    activity_router,
]

api_router = APIRouter(prefix="/api")
for r in MODULE_ROUTERS:
    api_router.include_router(r)


@api_router.get("/health", tags=["system"])
def health(db: Session = Depends(get_db)):
    db.execute(text("SELECT 1"))
    return {"status": "ok", "database": "ok"}
