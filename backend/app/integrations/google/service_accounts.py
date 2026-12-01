"""Pool of Google service accounts.

Drop service-account JSON key files into GOOGLE_SERVICE_ACCOUNTS_DIR
(default: backend/secrets/service_accounts/). Each file = one account.
Each site is assigned one account; the user adds that email as Owner in Search Console.
"""

import json
import logging
import threading
from dataclasses import dataclass
from pathlib import Path

import google.auth.transport.requests
from google.auth.exceptions import GoogleAuthError
from google.oauth2 import service_account

from app.core.config import settings

log = logging.getLogger(__name__)


class GoogleAuthFailed(Exception):
    pass


@dataclass(frozen=True)
class ServiceAccount:
    email: str
    path: Path


def load_pool() -> list[ServiceAccount]:
    """Reads the folder each call, so adding a key file needs no restart."""
    folder = Path(settings.GOOGLE_SERVICE_ACCOUNTS_DIR)
    if not folder.is_dir():
        return []
    pool = []
    for f in sorted(folder.glob("*.json")):
        try:
            data = json.loads(f.read_text())
        except (OSError, ValueError):
            log.warning("Skipping unreadable service account file %s", f.name)
            continue
        if data.get("type") == "service_account" and data.get("client_email"):
            pool.append(ServiceAccount(email=data["client_email"], path=f))
    return pool


_cache: dict[tuple[str, tuple[str, ...]], service_account.Credentials] = {}
_lock = threading.Lock()


def access_token(email: str, scopes: list[str]) -> str:
    """OAuth access token for a pool account. Cached until it expires."""
    key = (email, tuple(sorted(scopes)))
    with _lock:
        creds = _cache.get(key)
        if creds is None:
            sa = next((s for s in load_pool() if s.email == email), None)
            if sa is None:
                raise GoogleAuthFailed(f"Service account {email} is no longer configured")
            try:
                creds = service_account.Credentials.from_service_account_file(
                    str(sa.path), scopes=scopes
                )
            except (ValueError, OSError) as e:
                log.error("Service account key %s is invalid: %s", sa.path.name, e)
                raise GoogleAuthFailed(
                    "Google service account is misconfigured on the server. Contact the admin."
                ) from e
            _cache[key] = creds
        if not creds.valid:
            try:
                creds.refresh(google.auth.transport.requests.Request())
            except GoogleAuthError as e:
                _cache.pop(key, None)
                log.error("Google rejected service account %s: %s", email, e)
                raise GoogleAuthFailed(
                    "Google rejected the server's service account. Contact the admin."
                ) from e
        return creds.token
