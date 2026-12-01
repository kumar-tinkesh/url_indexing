from urllib.parse import urlsplit, urlunsplit

from app.core.domains import InvalidDomain, normalize_domain

MAX_URL_LENGTH = 2048


class InvalidURL(ValueError):
    pass


def normalize_url(raw: str) -> str:
    """Validates an http(s) URL, lowercases the host, drops the #fragment."""
    s = raw.strip()
    if not s:
        raise InvalidURL("Empty")
    if len(s) > MAX_URL_LENGTH:
        raise InvalidURL("URL is too long")
    try:
        parts = urlsplit(s)
        port = parts.port
    except ValueError:
        raise InvalidURL("Not a valid URL") from None
    if parts.scheme.lower() not in ("http", "https"):
        raise InvalidURL("Must start with http:// or https://")
    if parts.username or parts.password:
        raise InvalidURL("URLs with a username/password are not allowed")
    try:
        host = normalize_domain(parts.hostname or "")
    except InvalidDomain:
        raise InvalidURL("Not a valid domain") from None
    netloc = f"{host}:{port}" if port else host
    return urlunsplit((parts.scheme.lower(), netloc, parts.path or "/", parts.query, ""))


def url_host(url: str) -> str:
    return urlsplit(url).hostname or ""
