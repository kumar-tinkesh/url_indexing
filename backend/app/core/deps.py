"""Shared FastAPI dependencies: current user, admin-only, permission checks.

A request is authenticated by one of:
- session cookie (browser; httpOnly, set at login)
- Authorization: Bearer <session JWT>   (scripts that logged in)
- API key "uix_..." in X-API-Key or Authorization: Bearer

Usage in a router:
    user: User = Depends(get_current_user)        # any of the above
    user: User = Depends(get_session_user)        # logged-in session only (not API keys)
    user: User = Depends(get_verified_user)       # + email verified (if required)
    admin: User = Depends(require_admin)          # session only, admin role
    user: User = Depends(require_permission(Permission.GOOGLE_SUBMIT))
"""

from fastapi import Depends, HTTPException, Request, status
from fastapi.security import APIKeyHeader, HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.database import get_db
from app.core.permissions import Permission
from app.core.ratelimit import hit
from app.core.security import decode_access_token
from app.modules.apikeys import service as apikeys_service
from app.modules.users.models import Role, User

bearer = HTTPBearer(auto_error=False)
api_key_header = APIKeyHeader(name="X-API-Key", auto_error=False)

AUTH_SESSION = "session"
AUTH_API_KEY = "api_key"
SAFE_METHODS = {"GET", "HEAD", "OPTIONS"}


def _user_from_api_key(raw: str, request: Request, db: Session) -> User:
    found = apikeys_service.authenticate(db, raw)
    if found is None:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Invalid or revoked API key")
    key, user = found
    if not user.is_active:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Account is blocked")
    if not user.has_permission(Permission.API_ACCESS):
        raise HTTPException(status.HTTP_403_FORBIDDEN, "API access is not enabled for your account")
    retry_after = hit(f"apikey:{key.id}", settings.API_RATE_LIMIT_PER_MIN)
    if retry_after is not None:
        raise HTTPException(
            status.HTTP_429_TOO_MANY_REQUESTS,
            f"Rate limit: {settings.API_RATE_LIMIT_PER_MIN} requests/minute",
            headers={"Retry-After": str(retry_after)},
        )
    request.state.auth = AUTH_API_KEY
    request.state.api_key_id = key.id
    return user


def _check_origin(request: Request) -> None:
    """CSRF guard for cookie auth: state-changing requests must come from our frontend."""
    if request.method in SAFE_METHODS:
        return
    origin = request.headers.get("origin")
    if origin and origin.rstrip("/") not in settings.cors_origins_list:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Cross-site request blocked")


def get_current_user(
    request: Request,
    creds: HTTPAuthorizationCredentials | None = Depends(bearer),
    x_api_key: str | None = Depends(api_key_header),
    db: Session = Depends(get_db),
) -> User:
    token = x_api_key or (creds.credentials if creds else None)
    from_cookie = False
    if not token:
        token = request.cookies.get(settings.SESSION_COOKIE_NAME)
        from_cookie = token is not None
    if not token:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Not authenticated")
    if apikeys_service.looks_like_api_key(token):
        return _user_from_api_key(token, request, db)

    decoded = decode_access_token(token)
    user = db.get(User, decoded[0]) if decoded else None
    if user is None or decoded[1] != user.token_version:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Session expired. Please log in again.")
    if not user.is_active:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Account is blocked")
    if from_cookie:
        _check_origin(request)
    request.state.auth = AUTH_SESSION
    return user


def get_session_user(request: Request, user: User = Depends(get_current_user)) -> User:
    """Logged-in user only; API keys are refused (so a leaked key can't do account-level things)."""
    if getattr(request.state, "auth", None) != AUTH_SESSION:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Not available with an API key. Log in instead.")
    return user


def get_verified_user(user: User = Depends(get_current_user)) -> User:
    if settings.REQUIRE_EMAIL_VERIFICATION and not user.email_verified:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Please verify your email address first")
    return user


def require_admin(user: User = Depends(get_session_user)) -> User:
    if user.role != Role.ADMIN:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Admin only")
    return user


def require_permission(perm: str):
    def checker(user: User = Depends(get_current_user)) -> User:
        if not user.has_permission(perm):
            raise HTTPException(status.HTTP_403_FORBIDDEN, f"Permission '{perm}' not granted")
        return user

    return checker
