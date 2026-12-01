"""Search Console API calls.

`auth` is either a service-account email from our pool (str), or Bearer(token) for a
user who connected their own Google account via OAuth.
"""

from dataclasses import dataclass
from urllib.parse import quote, urlsplit

import requests

from app.integrations.google.service_accounts import access_token

SCOPE_READONLY = "https://www.googleapis.com/auth/webmasters.readonly"
SCOPE_FULL = "https://www.googleapis.com/auth/webmasters"  # needed to submit sitemaps
API = "https://www.googleapis.com/webmasters/v3"
INSPECT_URL = "https://searchconsole.googleapis.com/v1/urlInspection/index:inspect"
OWNER = "siteOwner"


class SearchConsoleError(Exception):
    pass


@dataclass(frozen=True)
class Bearer:
    token: str


Auth = str | Bearer


def _call(method: str, url: str, auth: Auth, scope: str, **kwargs) -> requests.Response:
    token = auth.token if isinstance(auth, Bearer) else access_token(auth, [scope])
    try:
        resp = requests.request(
            method, url, headers={"Authorization": f"Bearer {token}"}, timeout=30, **kwargs
        )
    except requests.RequestException as e:
        raise SearchConsoleError(f"Could not reach Search Console API: {type(e).__name__}") from e
    if resp.status_code >= 400:
        try:
            msg = resp.json()["error"]["message"]
        except (ValueError, KeyError, TypeError):
            msg = resp.text[:200]
        raise SearchConsoleError(f"Search Console API error {resp.status_code}: {msg}")
    return resp


def _enc(value: str) -> str:
    return quote(value, safe="")


# --- properties ---


def list_properties(auth: Auth) -> list[dict]:
    """Properties this service account was added to: [{siteUrl, permissionLevel}, ...]"""
    return _call("GET", f"{API}/sites", auth, SCOPE_READONLY).json().get("siteEntry", [])


def property_covers(site_url: str, host: str) -> bool:
    """Does a Search Console property include this host?

    Domain property  'sc-domain:example.com' covers example.com and all subdomains.
    URL-prefix       'https://www.example.com/' covers only that exact host.
    """
    if site_url.startswith("sc-domain:"):
        d = site_url.removeprefix("sc-domain:").lower()
        return host == d or host.endswith("." + d)
    return (urlsplit(site_url).hostname or "").lower() == host


def property_covers_url(site_url: str, url: str) -> bool:
    """Is this exact URL inside the property? URL-prefix properties also check scheme + path."""
    u = urlsplit(url)
    if site_url.startswith("sc-domain:"):
        return property_covers(site_url, (u.hostname or "").lower())
    p = urlsplit(site_url)
    return (
        p.scheme.lower() == u.scheme.lower()
        and p.netloc.lower() == u.netloc.lower()
        and (u.path or "/").startswith(p.path or "/")
    )


def property_for_url(entries: list[dict], url: str) -> str | None:
    """Best property that contains this exact URL (domain properties preferred)."""
    ok = [e["siteUrl"] for e in entries if e.get("siteUrl") and property_covers_url(e["siteUrl"], url)
          and e.get("permissionLevel") != "siteUnverifiedUser"]
    ok.sort(key=lambda s: not s.startswith("sc-domain:"))
    return ok[0] if ok else None


def find_property(entries: list[dict], host: str) -> dict | None:
    """Best property for host: owner access first, then domain property over URL-prefix."""
    matches = [e for e in entries if property_covers(e.get("siteUrl", ""), host)]
    matches.sort(
        key=lambda e: (
            e.get("permissionLevel") != OWNER,
            not e.get("siteUrl", "").startswith("sc-domain:"),
        )
    )
    return matches[0] if matches else None


# --- URL inspection ---


def inspect_url(auth: Auth, prop: str, url: str) -> dict:
    """Returns inspectionResult: {indexStatusResult: {verdict, coverageState, lastCrawlTime, ...}}"""
    resp = _call(
        "POST", INSPECT_URL, auth, SCOPE_READONLY,
        json={"inspectionUrl": url, "siteUrl": prop},
    )
    return resp.json().get("inspectionResult", {})


# --- sitemaps ---


def list_sitemaps(auth: Auth, prop: str) -> list[dict]:
    return _call("GET", f"{API}/sites/{_enc(prop)}/sitemaps", auth, SCOPE_READONLY).json().get(
        "sitemap", []
    )


def submit_sitemap(auth: Auth, prop: str, sitemap_url: str) -> None:
    _call("PUT", f"{API}/sites/{_enc(prop)}/sitemaps/{_enc(sitemap_url)}", auth, SCOPE_FULL)
