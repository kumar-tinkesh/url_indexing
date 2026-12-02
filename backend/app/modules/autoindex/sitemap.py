"""Read a sitemap (or sitemap index) into a list of (url, lastmod).

Fetched with core.net.safe_get (public hosts only). Only URLs on the site's own host are
kept. Gzipped sitemaps (.xml.gz) are not supported yet.
"""

import xml.etree.ElementTree as ET
from dataclasses import dataclass, field

import requests

from app.core.config import settings
from app.core.net import UnsafeURL, safe_get
from app.core.urls import InvalidURL, normalize_url, url_host

USER_AGENT = "URLIndexingBot/1.0 (+sitemap sync)"


class SitemapFetchError(Exception):
    pass


@dataclass
class SitemapEntry:
    url: str
    lastmod: str | None = None


@dataclass
class SitemapResult:
    entries: list[SitemapEntry] = field(default_factory=list)
    sitemaps_read: list[str] = field(default_factory=list)
    skipped_other_host: int = 0
    skipped_invalid: int = 0
    warnings: list[str] = field(default_factory=list)


def _local(tag: str) -> str:
    return tag.rsplit("}", 1)[-1]


def _child_text(el: ET.Element, name: str) -> str | None:
    for child in el:
        if _local(child.tag) == name:
            return (child.text or "").strip() or None
    return None


def parse_sitemap_xml(text: str) -> tuple[str, list[tuple[str, str | None]]]:
    """Returns ("urlset" | "sitemapindex", [(loc, lastmod)]). Raises SitemapFetchError."""
    if "<!ENTITY" in text[:5000]:
        raise SitemapFetchError("Sitemap contains XML entities, refusing to parse it")
    try:
        root = ET.fromstring(text.lstrip("﻿").strip())
    except ET.ParseError as e:
        raise SitemapFetchError(f"Not valid XML ({e})") from None
    kind = _local(root.tag)
    if kind not in ("urlset", "sitemapindex"):
        raise SitemapFetchError(f"Not a sitemap (root element is <{kind}>)")
    child_name = "url" if kind == "urlset" else "sitemap"
    out = []
    for el in root:
        if _local(el.tag) != child_name:
            continue
        loc = _child_text(el, "loc")
        if loc:
            out.append((loc, _child_text(el, "lastmod")))
    return kind, out


def _fetch(url: str) -> str:
    if url.lower().endswith(".gz"):
        raise SitemapFetchError(f"Gzipped sitemaps are not supported yet: {url}")
    limit = settings.AUTO_INDEX_MAX_SITEMAP_BYTES
    try:
        res = safe_get(url, timeout=20, max_bytes=limit + 1, user_agent=USER_AGENT)
    except UnsafeURL as e:
        raise SitemapFetchError(str(e)) from None
    except requests.RequestException as e:
        raise SitemapFetchError(f"Could not download {url}: {type(e).__name__}") from None
    if res.status != 200:
        raise SitemapFetchError(f"{url} returned HTTP {res.status}")
    if len(res.text.encode("utf-8", errors="ignore")) > limit:
        raise SitemapFetchError(f"{url} is larger than {limit // 1_000_000} MB")
    return res.text


def read_sitemap(sitemap_url: str, domain: str) -> SitemapResult:
    """Follows one level of sitemap index. Raises SitemapFetchError if the main file fails."""
    result = SitemapResult()
    kind, items = parse_sitemap_xml(_fetch(sitemap_url))
    result.sitemaps_read.append(sitemap_url)

    pages: list[tuple[str, str | None]] = []
    if kind == "urlset":
        pages = items
    else:
        children = items[: settings.AUTO_INDEX_MAX_CHILD_SITEMAPS]
        if len(items) > len(children):
            result.warnings.append(
                f"Sitemap index lists {len(items)} sitemaps; only the first {len(children)} are read"
            )
        for loc, _ in children:
            try:
                child_url = normalize_url(loc)
            except InvalidURL:
                result.skipped_invalid += 1
                continue
            if url_host(child_url) != domain:
                result.skipped_other_host += 1
                continue
            try:
                child_kind, child_items = parse_sitemap_xml(_fetch(child_url))
            except SitemapFetchError as e:
                result.warnings.append(str(e))
                continue
            if child_kind != "urlset":
                result.warnings.append(f"Nested sitemap index skipped: {child_url}")
                continue
            result.sitemaps_read.append(child_url)
            pages.extend(child_items)

    seen: set[str] = set()
    for loc, lastmod in pages:
        try:
            url = normalize_url(loc)
        except InvalidURL:
            result.skipped_invalid += 1
            continue
        if url_host(url) != domain:
            result.skipped_other_host += 1
            continue
        if url in seen:
            continue
        seen.add(url)
        result.entries.append(SitemapEntry(url, (lastmod or None) and lastmod[:40]))
        if len(result.entries) >= settings.AUTO_INDEX_MAX_URLS:
            result.warnings.append(f"Stopped at {settings.AUTO_INDEX_MAX_URLS} URLs")
            break
    return result
