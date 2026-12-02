"""Unit tests for sitemap parsing (no network)."""

import pytest

from app.modules.autoindex import sitemap
from app.modules.autoindex.sitemap import SitemapFetchError, parse_sitemap_xml, read_sitemap

URLSET = """<?xml version="1.0" encoding="UTF-8"?>
<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">
  <url><loc>https://www.example.com/</loc><lastmod>2026-12-01</lastmod></url>
  <url><loc> https://www.example.com/a </loc></url>
  <url><loc>https://other.example/x</loc></url>
  <url><loc>not a url</loc></url>
  <url><loc>https://www.example.com/a</loc></url>
</urlset>"""


def test_parse_urlset():
    kind, items = parse_sitemap_xml(URLSET)
    assert kind == "urlset"
    assert items[0] == ("https://www.example.com/", "2026-12-01")
    assert items[1] == ("https://www.example.com/a", None)


@pytest.mark.parametrize("text", ["<html></html>", "not xml", '<!DOCTYPE x [<!ENTITY a "b">]><urlset/>'])
def test_parse_rejects(text):
    with pytest.raises(SitemapFetchError):
        parse_sitemap_xml(text)


def test_read_sitemap_filters_and_follows_index(monkeypatch):
    files = {
        "https://www.example.com/sitemap.xml": """<sitemapindex xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">
            <sitemap><loc>https://www.example.com/pages.xml</loc></sitemap>
            <sitemap><loc>https://evil.example/s.xml</loc></sitemap>
            <sitemap><loc>https://www.example.com/missing.xml</loc></sitemap>
        </sitemapindex>""",
        "https://www.example.com/pages.xml": URLSET,
    }

    def fake_fetch(url):
        if url not in files:
            raise SitemapFetchError(f"{url} returned HTTP 404")
        return files[url]

    monkeypatch.setattr(sitemap, "_fetch", fake_fetch)
    res = read_sitemap("https://www.example.com/sitemap.xml", "www.example.com")
    assert [e.url for e in res.entries] == ["https://www.example.com/", "https://www.example.com/a"]
    assert res.entries[0].lastmod == "2026-12-01"
    assert res.skipped_other_host == 2  # evil.example child sitemap + other.example page
    assert res.skipped_invalid == 1
    assert any("404" in w for w in res.warnings)
    assert res.sitemaps_read == ["https://www.example.com/sitemap.xml", "https://www.example.com/pages.xml"]
