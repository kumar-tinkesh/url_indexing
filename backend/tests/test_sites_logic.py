"""Unit tests for site verification helpers (no DB, no network to real sites).

Run: docker compose exec backend sh -c "pip install -q pytest && pytest -q"
"""

import pytest

from app.core import net
from app.core.domains import InvalidDomain, normalize_domain
from app.integrations import indexnow
from app.integrations.google.search_console import find_property, property_covers


@pytest.mark.parametrize(
    "raw, expected",
    [
        ("example.com", "example.com"),
        ("  HTTPS://WWW.Example.com/some/path?q=1 ", "www.example.com"),
        ("http://blog.example.co.in:8080", "blog.example.co.in"),
        ("example.com.", "example.com"),
        ("bücher.de", "xn--bcher-kva.de"),
    ],
)
def test_normalize_domain_ok(raw, expected):
    assert normalize_domain(raw) == expected


@pytest.mark.parametrize(
    "raw", ["", "localhost", "192.168.1.1", "http://[::1]/", "exa mple.com", "-bad.com", "a..com"]
)
def test_normalize_domain_rejects(raw):
    with pytest.raises(InvalidDomain):
        normalize_domain(raw)


def test_property_covers():
    assert property_covers("sc-domain:example.com", "example.com")
    assert property_covers("sc-domain:example.com", "blog.example.com")
    assert not property_covers("sc-domain:example.com", "badexample.com")
    assert property_covers("https://www.example.com/", "www.example.com")
    assert not property_covers("https://www.example.com/", "example.com")


def test_find_property_prefers_owner_then_domain_property():
    entries = [
        {"siteUrl": "https://www.example.com/", "permissionLevel": "siteFullUser"},
        {"siteUrl": "https://www.example.com/", "permissionLevel": "siteOwner"},
        {"siteUrl": "sc-domain:example.com", "permissionLevel": "siteOwner"},
        {"siteUrl": "sc-domain:other.com", "permissionLevel": "siteOwner"},
    ]
    assert find_property(entries, "www.example.com")["siteUrl"] == "sc-domain:example.com"
    assert find_property(entries[:2], "www.example.com")["permissionLevel"] == "siteOwner"
    assert find_property(entries, "nope.org") is None


@pytest.mark.parametrize("host", ["localhost", "127.0.0.1", "10.0.0.5", "169.254.169.254", "db"])
def test_private_hosts_blocked(host):
    assert not net.is_public_host(host)
    with pytest.raises(net.UnsafeURL):
        net.safe_get(f"http://{host}/x.txt")


def test_check_key_file(monkeypatch):
    def fake(status, text):
        return lambda url: net.FetchResult(status=status, text=text, final_url=url)

    monkeypatch.setattr(indexnow, "safe_get", fake(200, "abc123\n"))
    assert indexnow.check_key_file("example.com", "abc123") is None

    monkeypatch.setattr(indexnow, "safe_get", fake(404, "not found"))
    assert "HTTP 404" in indexnow.check_key_file("example.com", "abc123")

    monkeypatch.setattr(indexnow, "safe_get", fake(200, "<html>home page</html>"))
    assert "not the key" in indexnow.check_key_file("example.com", "abc123")
