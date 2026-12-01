"""Unit tests for page facts, rule issues and LLM result handling (no network)."""

import pytest

from app.core.net import FetchResult
from app.integrations.llm.base import LLMClient, LLMError
from app.modules.ai import analysis, page_facts

GOOD_HTML = """<html lang="en"><head><title>Blue widgets guide</title>
<meta name="description" content="All about blue widgets">
<meta name="robots" content="index, follow">
<link rel="canonical" href="/guide/">
</head><body><h1>Blue widgets</h1>
<p>{words}</p>
<a href="/a">a</a><a href="/b">b</a><a href="https://www.example.com/c">c</a><a href="https://other.com/">x</a>
<script>var hidden = "not counted words here";</script>
</body></html>""".replace("{words}", "word " * 400)


def test_html_facts():
    f = page_facts._html_facts(GOOD_HTML, "https://www.example.com/guide/")
    assert f["title"] == "Blue widgets guide"
    assert f["canonical"] == "https://www.example.com/guide/"
    assert f["meta_robots"] == "index, follow"
    assert f["h1"] == "Blue widgets"
    assert f["internal_links"] == 3
    assert 400 <= f["word_count"] < 420  # script text excluded
    assert f["lang"] == "en"


def _facts(**over):
    base = dict(url="https://www.example.com/guide/", fetch_error=None, status=200,
                final_url="https://www.example.com/guide/", redirects=[], content_type="text/html",
                x_robots_tag=None, robots_txt_allows_googlebot=True, title="T", meta_description="D",
                meta_robots=None, meta_googlebot=None, canonical="https://www.example.com/guide/",
                word_count=600, internal_links=10)
    return {**base, **over}


def titles(f):
    return {i["title"]: i["severity"] for i in page_facts.rule_issues(f)}


def test_clean_page_has_no_issues():
    assert titles(_facts()) == {}


@pytest.mark.parametrize(
    "over, expected_title, sev",
    [
        ({"status": 404}, "Page returns HTTP 404", "high"),
        ({"meta_robots": "NoIndex, follow"}, "Page has a noindex meta tag", "high"),
        ({"x_robots_tag": "noindex"}, "X-Robots-Tag header says noindex", "high"),
        ({"robots_txt_allows_googlebot": False}, "Blocked by robots.txt", "high"),
        ({"canonical": "https://www.example.com/other/"}, "Canonical points to a different URL", "high"),
        ({"redirects": ["http://example.com/guide"]}, "URL redirects", "medium"),
        ({"word_count": 80}, "Thin content", "medium"),
        ({"title": None}, "Missing <title>", "medium"),
        ({"internal_links": 0}, "Few internal links on the page", "low"),
    ],
)
def test_rule_issues(over, expected_title, sev):
    assert titles(_facts(**over)).get(expected_title) == sev


def test_canonical_trailing_slash_and_www_are_same_page():
    assert titles(_facts(canonical="https://example.com/guide")) == {}


def test_fetch_error_short_circuits():
    f = {"url": "https://x.com/", "fetch_error": "Could not load the page: ConnectTimeout"}
    assert list(titles(f)) == ["Page could not be loaded"]


def test_robots_txt(monkeypatch):
    def fake(text, status=200):
        return lambda url, **k: FetchResult(status=status, text=text, final_url=url)

    monkeypatch.setattr(page_facts, "safe_get", fake("User-agent: *\nDisallow: /private/"))
    assert page_facts._robots_allows("https://example.com/private/x") is False
    assert page_facts._robots_allows("https://example.com/blog/x") is True
    monkeypatch.setattr(page_facts, "safe_get", fake("", 404))
    assert page_facts._robots_allows("https://example.com/private/x") is True
    monkeypatch.setattr(page_facts, "safe_get", fake("", 503))
    assert page_facts._robots_allows("https://example.com/x") is None


class FakeLLM(LLMClient):
    name = "fake"

    def __init__(self, reply):
        self.reply, self.calls = reply, []

    def chat(self, messages, **kw):
        self.calls.append((messages, kw))
        if isinstance(self.reply, Exception):
            raise self.reply
        return self.reply


def test_llm_cannot_drop_a_blocker():
    facts = _facts(meta_robots="noindex")
    facts["issues"] = page_facts.rule_issues(facts)
    llm = FakeLLM('{"verdict":"ok","summary":"Looks fine","issues":[],"next_steps":["Wait"]}')
    out = analysis.llm_analysis(llm, facts, None)
    assert out["verdict"] == "problem"  # recomputed from issues, not trusted from the model
    assert out["issues"][0]["title"] == "Page has a noindex meta tag"
    assert out["next_steps"] == ["Wait"]
    assert llm.calls[0][1]["json_mode"] is True


def test_llm_output_is_sanitised():
    facts = _facts()
    facts["issues"] = []
    reply = '{"summary":"s","issues":[{"severity":"critical","title":"Weak links","fix":"Add links"},"junk"],"next_steps":["a","b","c","d","e"]}'
    out = analysis.llm_analysis(FakeLLM(reply), facts, {"index_detail": "Discovered - currently not indexed"})
    assert out["issues"] == [{"severity": "medium", "title": "Weak links", "evidence": "", "fix": "Add links"}]
    assert len(out["next_steps"]) == 4
    assert out["verdict"] == "warning"


def test_llm_errors():
    facts = _facts()
    facts["issues"] = []
    with pytest.raises(LLMError):
        analysis.llm_analysis(FakeLLM("not json"), facts, None)
    with pytest.raises(LLMError):
        analysis.llm_analysis(FakeLLM(LLMError("timeout")), facts, None)


def test_rules_analysis_without_llm():
    facts = _facts(status=500)
    facts["issues"] = page_facts.rule_issues(facts)
    out = analysis.rules_analysis(facts)
    assert out["verdict"] == "problem" and "HTTP 500" in out["summary"]
