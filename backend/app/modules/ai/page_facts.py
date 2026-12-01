"""Collect technical facts about a page + rule-based issues. No AI here.

These facts are what the LLM reasons over, so they must be accurate on their own.
"""

import re
from urllib.parse import urljoin, urlsplit
from urllib.robotparser import RobotFileParser

import requests
from bs4 import BeautifulSoup

from app.checkers.base import comparable
from app.core.net import UnsafeURL, safe_get

BROWSER_UA = "Mozilla/5.0 (compatible; URLIndexingBot/1.0; +page-audit)"
MAX_HTML_BYTES = 1_500_000
THIN_CONTENT_WORDS = 250


def _robots_allows(url: str) -> bool | None:
    """True/False from robots.txt for Googlebot; None if robots.txt couldn't be read."""
    p = urlsplit(url)
    try:
        res = safe_get(f"{p.scheme}://{p.netloc}/robots.txt", max_bytes=500_000, user_agent=BROWSER_UA)
    except (UnsafeURL, requests.RequestException):
        return None
    if 400 <= res.status < 500:
        return True  # Google: a 4xx robots.txt means "no restrictions"
    if res.status != 200:
        return None  # 5xx etc.: unknown (Google may pause crawling)
    rp = RobotFileParser()
    rp.parse(res.text.splitlines())
    return rp.can_fetch("Googlebot", url)


def _has_noindex(value: str | None) -> bool:
    return bool(value) and "noindex" in value.lower().replace(" ", "")


def collect(url: str) -> dict:
    facts: dict = {"url": url, "fetch_error": None}
    try:
        res = safe_get(url, timeout=15, max_redirects=5, max_bytes=MAX_HTML_BYTES, user_agent=BROWSER_UA)
    except UnsafeURL as e:
        facts["fetch_error"] = str(e)
    except requests.RequestException as e:
        facts["fetch_error"] = f"Could not load the page: {type(e).__name__}"

    if facts["fetch_error"] is None:
        content_type = res.headers.get("content-type", "")
        facts.update(
            status=res.status,
            final_url=res.final_url,
            redirects=res.redirects,
            content_type=content_type.split(";")[0].strip(),
            x_robots_tag=res.headers.get("x-robots-tag"),
        )
        if "html" in content_type.lower():
            facts.update(_html_facts(res.text, res.final_url))
    facts["robots_txt_allows_googlebot"] = _robots_allows(url)
    facts["issues"] = rule_issues(facts)
    return facts


def _html_facts(html: str, base_url: str) -> dict:
    soup = BeautifulSoup(html, "html.parser")

    def meta(name: str) -> str | None:
        tag = soup.find("meta", attrs={"name": re.compile(f"^{name}$", re.I)})
        return tag.get("content") if tag else None

    canonical_tag = soup.find("link", rel=lambda v: v and "canonical" in [x.lower() for x in (v if isinstance(v, list) else [v])])
    canonical = urljoin(base_url, canonical_tag["href"]) if canonical_tag and canonical_tag.get("href") else None

    host = urlsplit(base_url).hostname
    internal_links = sum(
        1 for a in soup.find_all("a", href=True) if urlsplit(urljoin(base_url, a["href"])).hostname == host
    )
    for tag in soup(["script", "style", "noscript", "template"]):
        tag.decompose()
    text = soup.get_text(" ", strip=True)

    title = soup.title.get_text(strip=True) if soup.title else None
    h1 = soup.find("h1")
    return {
        "title": title or None,
        "meta_description": meta("description"),
        "meta_robots": meta("robots"),
        "meta_googlebot": meta("googlebot"),
        "canonical": canonical,
        "h1": h1.get_text(" ", strip=True)[:200] if h1 else None,
        "word_count": len(text.split()),
        "internal_links": internal_links,
        "lang": (soup.html.get("lang") if soup.html else None),
    }


def rule_issues(f: dict) -> list[dict]:
    """Deterministic findings. severity: high (blocks indexing) / medium / low."""
    issues: list[dict] = []

    def add(severity: str, title: str, evidence: str, fix: str) -> None:
        issues.append({"severity": severity, "title": title, "evidence": evidence, "fix": fix})

    if f.get("fetch_error"):
        add("high", "Page could not be loaded", f["fetch_error"],
            "Make sure the page is online and publicly reachable without login.")
        return issues

    status = f.get("status")
    if status != 200:
        add("high", f"Page returns HTTP {status}", f"Final status code is {status}.",
            "Google only indexes pages that return 200 OK. Fix the server response.")
    if f.get("redirects"):
        add("medium", "URL redirects", f"{f['url']} redirects to {f.get('final_url')}.",
            "Submit and link to the final URL instead of the redirecting one.")
    if _has_noindex(f.get("meta_robots")) or _has_noindex(f.get("meta_googlebot")):
        add("high", "Page has a noindex meta tag",
            f"meta robots = {f.get('meta_robots') or f.get('meta_googlebot')!r}",
            "Remove 'noindex' from the robots meta tag (check your SEO plugin settings).")
    if _has_noindex(f.get("x_robots_tag")):
        add("high", "X-Robots-Tag header says noindex", f"X-Robots-Tag: {f['x_robots_tag']}",
            "Remove 'noindex' from the X-Robots-Tag HTTP header in your server/CDN config.")
    if f.get("robots_txt_allows_googlebot") is False:
        add("high", "Blocked by robots.txt", "robots.txt disallows Googlebot for this URL.",
            "Remove or narrow the Disallow rule in robots.txt.")
    canonical = f.get("canonical")
    if canonical and comparable(canonical) != comparable(f.get("final_url") or f["url"]):
        add("high", "Canonical points to a different URL", f"canonical = {canonical}",
            "If this page should be indexed, set its canonical to itself.")
    if status == 200 and f.get("content_type") and "html" not in f["content_type"]:
        add("low", "Not an HTML page", f"Content-Type is {f['content_type']}.",
            "Non-HTML files can be indexed but rank differently; make sure this is intended.")
    if "word_count" in f:
        if not f.get("title"):
            add("medium", "Missing <title>", "No title tag found.", "Add a unique, descriptive title.")
        if f["word_count"] < THIN_CONTENT_WORDS:
            add("medium", "Thin content", f"Only about {f['word_count']} words of visible text.",
                "Add useful, original content. Thin pages are often 'Crawled - currently not indexed'.")
        if not f.get("meta_description"):
            add("low", "Missing meta description", "No meta description found.",
                "Add a short summary; it helps the search snippet.")
        if f.get("internal_links", 0) < 3:
            add("low", "Few internal links on the page", f"{f.get('internal_links', 0)} internal links.",
                "Link to and from related pages so Google can discover and value this page.")
    return issues
