"""Safe outbound HTTP for user-supplied hosts.

Users give us domains; we fetch from them (e.g. the IndexNow key file). Without
checks, someone could point a domain at 127.0.0.1 / 10.x / the db container and
make our server probe internal services (SSRF). safe_get() only talks to public
IPs and re-checks every redirect hop.

Known gap: DNS could change between our check and the request (DNS rebinding).
Callers only read the response (key files, page HTML for audits) and never return raw
bodies to users, which limits what a rebinding attack could leak.
"""

import ipaddress
import socket
from dataclasses import dataclass, field
from urllib.parse import urljoin, urlsplit

import requests

USER_AGENT = "URLIndexingBot/1.0 (+site verification)"


class UnsafeURL(Exception):
    pass


@dataclass
class FetchResult:
    status: int
    text: str
    final_url: str
    headers: dict[str, str] = field(default_factory=dict)  # lower-cased names
    redirects: list[str] = field(default_factory=list)  # URLs we were redirected from


def is_public_host(host: str) -> bool:
    try:
        infos = socket.getaddrinfo(host, None)
    except (socket.gaierror, UnicodeError):
        return False
    if not infos:
        return False
    return all(ipaddress.ip_address(info[4][0].split("%")[0]).is_global for info in infos)


def safe_get(
    url: str,
    timeout: float = 10,
    max_redirects: int = 3,
    max_bytes: int = 16_384,
    user_agent: str = USER_AGENT,
) -> FetchResult:
    """GET a URL on a public host. Raises UnsafeURL or requests.RequestException."""
    redirects: list[str] = []
    for _ in range(max_redirects + 1):
        parts = urlsplit(url)
        if parts.scheme not in ("http", "https") or not parts.hostname:
            raise UnsafeURL(f"Unsupported URL: {url}")
        if not is_public_host(parts.hostname):
            raise UnsafeURL(f"{parts.hostname} does not resolve to a public address")

        with requests.get(
            url,
            timeout=timeout,
            allow_redirects=False,
            stream=True,
            headers={"User-Agent": user_agent},
        ) as resp:
            if resp.is_redirect and "location" in resp.headers:
                redirects.append(url)
                url = urljoin(url, resp.headers["location"])
                continue
            body = resp.raw.read(max_bytes, decode_content=True)
            return FetchResult(
                status=resp.status_code,
                text=body.decode(resp.encoding or "utf-8", errors="replace"),
                final_url=url,
                headers={k.lower(): v for k, v in resp.headers.items()},
                redirects=redirects,
            )
    raise UnsafeURL("Too many redirects")
