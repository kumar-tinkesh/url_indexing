"""Connect a user's own Google Search Console via OAuth, and use it for API calls.

Tokens: the refresh token is stored encrypted in gsc_connections; short-lived access
tokens and the property list are cached (encrypted) in Redis.
"""

import json
import logging
import secrets
from datetime import UTC, datetime

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.crypto import decrypt, encrypt
from app.core.redis import get_redis
from app.integrations.google import oauth, search_console
from app.integrations.google.search_console import Bearer
from app.modules.gsc.models import GscConnection

log = logging.getLogger(__name__)

STATE_TTL = 600
PROPERTIES_TTL = 600


class GscError(Exception):
    pass


def get_connection(db: Session, user_id: int) -> GscConnection | None:
    return db.scalar(select(GscConnection).where(GscConnection.user_id == user_id))


def start_connect(user_id: int) -> str:
    if not oauth.configured():
        raise GscError("Google sign-in is not configured on this server")
    state = secrets.token_urlsafe(32)
    get_redis().set(f"gsc_state:{state}", user_id, ex=STATE_TTL)
    return oauth.authorization_url(state)


def finish_connect(db: Session, state: str, code: str) -> GscConnection:
    """OAuth callback. The state (single use, 10 min) tells us which user started it."""
    user_id = get_redis().getdel(f"gsc_state:{state}") if state else None
    if not user_id:
        raise GscError("This sign-in link expired. Please try connecting again.")
    tokens = oauth.exchange_code(code)
    refresh_token = tokens.get("refresh_token")
    if not refresh_token:
        raise GscError("Google did not grant offline access. Please try again.")
    scopes = tokens.get("scope", "")
    if "webmasters" not in scopes:
        raise GscError("Search Console permission was not granted. Please allow it and try again.")

    conn = get_connection(db, int(user_id)) or GscConnection(user_id=int(user_id))
    conn.refresh_token_enc = encrypt(refresh_token)
    conn.scopes = scopes
    conn.google_email = oauth.user_email(tokens["access_token"])
    conn.last_error = None
    db.add(conn)
    db.commit()
    db.refresh(conn)
    _cache_access_token(conn.user_id, tokens["access_token"], int(tokens.get("expires_in", 3600)))
    get_redis().delete(f"gsc_props:{conn.user_id}")
    return conn


def _cache_access_token(user_id: int, token: str, expires_in: int) -> None:
    get_redis().set(f"gsc_at:{user_id}", encrypt(token), ex=max(60, expires_in - 120))


def bearer(db: Session, user_id: int) -> Bearer | None:
    """Access token for the user's Google account, or None if not connected / revoked."""
    conn = get_connection(db, user_id)
    if conn is None or conn.last_error:
        return None
    cached = get_redis().get(f"gsc_at:{user_id}")
    token = decrypt(cached) if cached else None
    if token is None:
        refresh_token = decrypt(conn.refresh_token_enc)
        if refresh_token is None:
            conn.last_error = "Stored token can't be decrypted (encryption key changed). Reconnect."
            db.commit()
            return None
        try:
            tokens = oauth.refresh(refresh_token)
        except oauth.OAuthError as e:
            if e.revoked:
                conn.last_error = "Google access was removed. Reconnect Search Console."
                db.commit()
            log.warning("GSC token refresh failed for user %s: %s", user_id, e)
            return None
        token = tokens["access_token"]
        _cache_access_token(user_id, token, int(tokens.get("expires_in", 3600)))
    conn.last_used_at = datetime.now(UTC)
    db.commit()
    return Bearer(token)


def properties(db: Session, user_id: int, refresh: bool = False) -> list[dict]:
    """[{siteUrl, permissionLevel}] the user's Google account can access (cached 10 min)."""
    key = f"gsc_props:{user_id}"
    r = get_redis()
    if not refresh and (cached := r.get(key)):
        return json.loads(cached)
    auth = bearer(db, user_id)
    if auth is None:
        raise GscError("Search Console is not connected")
    try:
        props = search_console.list_properties(auth)
    except search_console.SearchConsoleError as e:
        raise GscError(str(e)) from e
    r.set(key, json.dumps(props), ex=PROPERTIES_TTL)
    return props


def access_for_url(db: Session, user_id: int, url: str) -> tuple[Bearer, str] | None:
    """(auth, property) to use for this URL via the user's own connection, if any."""
    try:
        props = properties(db, user_id)
    except GscError:
        return None
    prop = search_console.property_for_url(props, url)
    if prop is None:
        return None
    auth = bearer(db, user_id)
    return (auth, prop) if auth else None


def disconnect(db: Session, user_id: int) -> None:
    conn = get_connection(db, user_id)
    if conn is None:
        return
    token = decrypt(conn.refresh_token_enc)
    if token:
        oauth.revoke(token)
    db.delete(conn)
    db.commit()
    get_redis().delete(f"gsc_at:{user_id}", f"gsc_props:{user_id}")
