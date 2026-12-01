"""Google OAuth 2.0 (web server flow) for "Connect Search Console".

Setup (Google Cloud Console): create an OAuth client of type "Web application", add
GOOGLE_OAUTH_REDIRECT_URI as an authorized redirect URI, enable the Search Console API.
"""

from urllib.parse import urlencode

import requests

from app.core.config import settings

AUTH_URL = "https://accounts.google.com/o/oauth2/v2/auth"
TOKEN_URL = "https://oauth2.googleapis.com/token"
REVOKE_URL = "https://oauth2.googleapis.com/revoke"
USERINFO_URL = "https://openidconnect.googleapis.com/v1/userinfo"
SCOPES = ["openid", "email", "https://www.googleapis.com/auth/webmasters"]


class OAuthError(Exception):
    def __init__(self, message: str, revoked: bool = False):
        super().__init__(message)
        self.revoked = revoked  # refresh token no longer valid -> user must reconnect


def configured() -> bool:
    return bool(settings.GOOGLE_OAUTH_CLIENT_ID and settings.GOOGLE_OAUTH_CLIENT_SECRET)


def authorization_url(state: str) -> str:
    return AUTH_URL + "?" + urlencode({
        "client_id": settings.GOOGLE_OAUTH_CLIENT_ID,
        "redirect_uri": settings.GOOGLE_OAUTH_REDIRECT_URI,
        "response_type": "code",
        "scope": " ".join(SCOPES),
        "access_type": "offline",  # we need a refresh token
        "prompt": "consent",  # always return a refresh token, even on reconnect
        "include_granted_scopes": "true",
        "state": state,
    })


def _post(url: str, data: dict) -> dict:
    try:
        resp = requests.post(url, data=data, timeout=20)
    except requests.RequestException as e:
        raise OAuthError(f"Could not reach Google: {type(e).__name__}") from e
    try:
        body = resp.json()
    except ValueError:
        body = {}
    if resp.status_code != 200:
        err = body.get("error", f"HTTP {resp.status_code}")
        raise OAuthError(f"Google OAuth error: {err}", revoked=err == "invalid_grant")
    return body


def exchange_code(code: str) -> dict:
    """{access_token, refresh_token, expires_in, scope, ...}"""
    return _post(TOKEN_URL, {
        "code": code,
        "client_id": settings.GOOGLE_OAUTH_CLIENT_ID,
        "client_secret": settings.GOOGLE_OAUTH_CLIENT_SECRET,
        "redirect_uri": settings.GOOGLE_OAUTH_REDIRECT_URI,
        "grant_type": "authorization_code",
    })


def refresh(refresh_token: str) -> dict:
    """{access_token, expires_in, ...}. Raises OAuthError(revoked=True) if access was removed."""
    return _post(TOKEN_URL, {
        "refresh_token": refresh_token,
        "client_id": settings.GOOGLE_OAUTH_CLIENT_ID,
        "client_secret": settings.GOOGLE_OAUTH_CLIENT_SECRET,
        "grant_type": "refresh_token",
    })


def revoke(token: str) -> None:
    try:
        requests.post(REVOKE_URL, data={"token": token}, timeout=10)
    except requests.RequestException:
        pass  # best effort; we delete our copy anyway


def user_email(access_token: str) -> str | None:
    try:
        resp = requests.get(USERINFO_URL, headers={"Authorization": f"Bearer {access_token}"}, timeout=10)
        return resp.json().get("email") if resp.status_code == 200 else None
    except (requests.RequestException, ValueError):
        return None
