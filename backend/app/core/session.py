"""httpOnly session cookie helpers (the browser never sees the token in JS)."""

from fastapi import Response

from app.core.config import settings
from app.core.security import create_access_token
from app.modules.users.models import User


def set_session_cookie(response: Response, user: User) -> None:
    response.set_cookie(
        settings.SESSION_COOKIE_NAME,
        create_access_token(user.id, user.token_version),
        max_age=settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60,
        httponly=True,
        secure=settings.COOKIE_SECURE,
        samesite="lax",
        path="/",
    )


def clear_session_cookie(response: Response) -> None:
    response.delete_cookie(
        settings.SESSION_COOKIE_NAME, path="/", secure=settings.COOKIE_SECURE, httponly=True, samesite="lax"
    )
