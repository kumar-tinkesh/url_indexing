"""Connect your own Google Search Console (OAuth)."""

import logging
from datetime import datetime
from urllib.parse import urlencode

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.responses import RedirectResponse
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.database import get_db
from app.core.deps import get_session_user
from app.core.permissions import Permission
from app.integrations.google import oauth
from app.modules.gsc import service
from app.modules.users.models import User

log = logging.getLogger(__name__)
router = APIRouter(prefix="/gsc", tags=["search-console"])


class GscStatus(BaseModel):
    configured: bool  # server has Google OAuth credentials
    allowed: bool  # user has the gsc_connect permission
    connected: bool
    google_email: str | None = None
    connected_at: datetime | None = None
    last_error: str | None = None


class Property(BaseModel):
    site_url: str
    permission: str


def _gsc_user(user: User = Depends(get_session_user)) -> User:
    if not user.has_permission(Permission.GSC_CONNECT):
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Search Console is not enabled for your account")
    return user


def _frontend(**params) -> RedirectResponse:
    return RedirectResponse(f"{settings.FRONTEND_URL.rstrip('/')}/integrations?{urlencode(params)}", 303)


@router.get("/status", response_model=GscStatus)
def gsc_status(user: User = Depends(get_session_user), db: Session = Depends(get_db)):
    conn = service.get_connection(db, user.id)
    return GscStatus(
        configured=oauth.configured(),
        allowed=user.has_permission(Permission.GSC_CONNECT),
        connected=conn is not None,
        google_email=conn.google_email if conn else None,
        connected_at=conn.created_at if conn else None,
        last_error=conn.last_error if conn else None,
    )


@router.post("/connect")
def connect(user: User = Depends(_gsc_user)):
    """Returns the Google sign-in URL; the browser goes there next."""
    try:
        return {"auth_url": service.start_connect(user.id)}
    except service.GscError as e:
        raise HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE, str(e)) from None


@router.get("/callback", include_in_schema=False)
def callback(state: str = "", code: str = "", error: str = "", db: Session = Depends(get_db)):
    """Google redirects here after sign-in; we send the user back to the frontend."""
    if error:
        return _frontend(gsc="error", reason="You cancelled the Google sign-in" if error == "access_denied" else error)
    try:
        service.finish_connect(db, state, code)
    except (service.GscError, oauth.OAuthError) as e:
        log.warning("GSC connect failed: %s", e)
        return _frontend(gsc="error", reason=str(e))
    return _frontend(gsc="connected")


@router.get("/properties", response_model=list[Property])
def list_properties(refresh: bool = False, user: User = Depends(_gsc_user), db: Session = Depends(get_db)):
    try:
        props = service.properties(db, user.id, refresh=refresh)
    except service.GscError as e:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, str(e)) from None
    return [Property(site_url=p.get("siteUrl", ""), permission=p.get("permissionLevel", "")) for p in props]


@router.delete("", status_code=status.HTTP_204_NO_CONTENT)
def disconnect(user: User = Depends(get_session_user), db: Session = Depends(get_db)):
    service.disconnect(db, user.id)
