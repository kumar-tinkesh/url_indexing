"""IndexNow key handling (verification). Submitting URLs lives in engines/indexnow.py."""

import secrets

import requests

from app.core.net import UnsafeURL, safe_get


def generate_key() -> str:
    return secrets.token_hex(16)  # 32 hex chars; spec allows 8-128 of [a-zA-Z0-9-]


def key_file_url(domain: str, key: str) -> str:
    return f"https://{domain}/{key}.txt"


def check_key_file(domain: str, key: str) -> str | None:
    """None if the key file is correct, otherwise a human-readable error."""
    url = key_file_url(domain, key)
    try:
        res = safe_get(url)
    except UnsafeURL as e:
        return str(e)
    except requests.RequestException as e:
        return f"Could not reach {url}: {type(e).__name__}"
    if res.status != 200:
        return f"{url} returned HTTP {res.status} (expected 200)"
    if res.text.strip() != key:
        return f"{url} was found but its content is not the key"
    return None
