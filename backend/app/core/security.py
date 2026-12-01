"""Password hashing + signed tokens (sessions, email verification, password reset)."""

from datetime import UTC, datetime, timedelta

import bcrypt
import jwt

from app.core.config import settings

ALGORITHM = "HS256"


def hash_password(password: str) -> str:
    return bcrypt.hashpw(password.encode(), bcrypt.gensalt()).decode()


def verify_password(password: str, password_hash: str) -> bool:
    return bcrypt.checkpw(password.encode(), password_hash.encode())


def _encode(payload: dict, minutes: int) -> str:
    payload = {**payload, "exp": datetime.now(UTC) + timedelta(minutes=minutes)}
    return jwt.encode(payload, settings.SECRET_KEY, ALGORITHM)


def _decode(token: str) -> dict | None:
    try:
        return jwt.decode(token, settings.SECRET_KEY, algorithms=[ALGORITHM])
    except jwt.PyJWTError:
        return None


# --- sessions ---
# "ver" = user.token_version at login. Bumping token_version (password change/reset)
# invalidates every existing session.


def create_access_token(user_id: int, token_version: int = 0) -> str:
    return _encode(
        {"sub": str(user_id), "ver": token_version, "typ": "session"},
        settings.ACCESS_TOKEN_EXPIRE_MINUTES,
    )


def decode_access_token(token: str) -> tuple[int, int] | None:
    """(user_id, token_version) or None."""
    p = _decode(token)
    if not p or p.get("typ", "session") != "session":
        return None
    try:
        return int(p["sub"]), int(p.get("ver", 0))
    except (KeyError, ValueError):
        return None


# --- one-purpose tokens for email links ---

VERIFY_EMAIL = "verify_email"
RESET_PASSWORD = "reset_password"
PURPOSE_MINUTES = {VERIFY_EMAIL: 48 * 60, RESET_PASSWORD: 60}


def create_purpose_token(purpose: str, user_id: int, **claims) -> str:
    return _encode({"sub": str(user_id), "typ": purpose, **claims}, PURPOSE_MINUTES[purpose])


def decode_purpose_token(token: str, purpose: str) -> dict | None:
    p = _decode(token)
    if not p or p.get("typ") != purpose:
        return None
    return p
