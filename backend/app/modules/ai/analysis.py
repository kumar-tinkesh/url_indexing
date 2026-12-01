"""Turn page facts (+ Google's status, if known) into a verdict and fix list.

With an LLM: the model explains and prioritises, grounded in the facts.
Without one (or if it fails): a rule-based result from page_facts.rule_issues.
"""

import json

from app.integrations.llm import LLMClient, LLMError

SEVERITIES = ("high", "medium", "low")
VERDICTS = ("ok", "warning", "problem")

SYSTEM_PROMPT = """You are a technical SEO auditor. You explain why a web page may not be \
indexed by Google and what to do about it.

You get JSON with:
- "facts": measured facts about the page (HTTP status, redirects, robots meta, X-Robots-Tag, \
robots.txt result, canonical, title, word count, internal links) and "issues" found by rules.
- "google": what Google reports for this URL, if known (index_status, coverage detail such as \
"Crawled - currently not indexed", last crawl time), else null.

Rules:
- Base every claim on the given data. Do not invent facts. If something is unknown, say so.
- Rule issues marked "high" are real blockers; keep them, you may reword them.
- Use Google's coverage detail when present: e.g. "Discovered - currently not indexed" usually \
means crawl budget / weak internal linking; "Crawled - currently not indexed" usually means \
quality / duplication.
- Fixes must be concrete and short. Plain English, no marketing.

Reply with ONLY a JSON object:
{
  "verdict": "ok" | "warning" | "problem",
  "summary": "2-3 sentences: the most likely reason and the single most important fix",
  "issues": [{"severity": "high"|"medium"|"low", "title": str, "evidence": str, "fix": str}],
  "next_steps": [str, ...]   // up to 4, in order
}
"verdict" is "problem" if any high issue exists, "warning" if only medium, else "ok"."""


def _verdict(issues: list[dict]) -> str:
    sev = {i.get("severity") for i in issues}
    return "problem" if "high" in sev else "warning" if "medium" in sev else "ok"


def rules_analysis(facts: dict, google: dict | None = None) -> dict:
    issues = facts.get("issues", [])
    verdict = _verdict(issues)
    if issues:
        top = sorted(issues, key=lambda i: SEVERITIES.index(i["severity"]))[0]
        summary = f"{top['title']}. {top['fix']}"
    else:
        summary = "No technical blockers found on the page."
        if google and google.get("index_detail"):
            summary += f" Google reports: {google['index_detail']}."
    return {"verdict": verdict, "summary": summary, "issues": issues, "next_steps": []}


def _clean(data: dict, fallback: dict) -> dict:
    """Keep only well-formed fields from the model's answer."""
    issues = []
    for i in data.get("issues") or []:
        if isinstance(i, dict) and i.get("title"):
            issues.append({
                "severity": i.get("severity") if i.get("severity") in SEVERITIES else "medium",
                "title": str(i["title"])[:200],
                "evidence": str(i.get("evidence") or "")[:500],
                "fix": str(i.get("fix") or "")[:500],
            })
    # never let the model drop a rule-detected blocker
    titles = {i["title"].lower() for i in issues}
    for i in fallback["issues"]:
        if i["severity"] == "high" and i["title"].lower() not in titles:
            issues.insert(0, i)
    steps = [str(s)[:300] for s in (data.get("next_steps") or []) if s][:4]
    summary = str(data.get("summary") or fallback["summary"])[:1000]
    return {"verdict": _verdict(issues), "summary": summary, "issues": issues, "next_steps": steps}


def llm_analysis(llm: LLMClient, facts: dict, google: dict | None) -> dict:
    """Raises LLMError if the model call fails."""
    payload = json.dumps({"facts": facts, "google": google}, default=str)[:20_000]
    data = llm.json(SYSTEM_PROMPT, payload, temperature=0.1, max_tokens=1500)
    if not isinstance(data.get("issues", []), list):
        raise LLMError("Model returned issues in the wrong shape")
    return _clean(data, rules_analysis(facts, google))
