"""AI page checks: 'Why isn't this URL indexed?' and 'Check this page before submitting'.

Flow: validate URL belongs to the user -> reuse a recent result if any -> fetch facts ->
charge credits -> ask the LLM -> on LLM failure refund and fall back to rules.
"""

import logging
from datetime import UTC, datetime, timedelta

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.urls import InvalidURL, normalize_url, url_host
from app.integrations.llm import LLMError, get_llm
from app.modules.ai import analysis, page_facts
from app.modules.ai.models import PageAudit
from app.modules.credits.models import CreditReason
from app.modules.credits.service import InsufficientCredits, change_credits
from app.modules.sites.models import Site
from app.modules.submissions.models import Submission, UrlItem
from app.modules.users.models import User

log = logging.getLogger(__name__)


class AuditRejected(Exception):
    pass


def _google_context(item: UrlItem | None) -> dict | None:
    if item is None:
        return None
    return {
        "submitted_at": item.submitted_at,
        "index_status": item.index_status,
        "index_detail": item.index_detail,
        "index_source": item.index_source,
        "last_crawl_at": item.last_crawl_at,
        "checks_done": item.check_count,
    }


def _same_google_status(cached: dict | None, current: dict) -> bool:
    if cached is None:
        return False
    return all(cached.get(k) == current.get(k) for k in ("index_status", "index_detail"))


def _cached(db: Session, user_id: int, url: str) -> PageAudit | None:
    since = datetime.now(UTC) - timedelta(hours=settings.AI_AUDIT_CACHE_HOURS)
    return db.scalar(
        select(PageAudit)
        .where(PageAudit.user_id == user_id, PageAudit.url == url, PageAudit.created_at >= since)
        .order_by(PageAudit.id.desc())
    )


def get_url_item(db: Session, user_id: int, url_item_id: int) -> UrlItem | None:
    return db.scalar(
        select(UrlItem)
        .join(Submission, UrlItem.submission_id == Submission.id)
        .where(UrlItem.id == url_item_id, Submission.user_id == user_id)
    )


def run_audit(db: Session, user: User, raw_url: str, item: UrlItem | None = None) -> tuple[PageAudit, bool]:
    """Returns (audit, cached). Raises AuditRejected or credits.InsufficientCredits."""
    try:
        url = normalize_url(raw_url)
    except InvalidURL as e:
        raise AuditRejected(str(e)) from None
    host = url_host(url)
    if not db.scalar(select(Site.id).where(Site.user_id == user.id, Site.domain == host)):
        raise AuditRejected(f"Add {host} in My Sites first. You can only check your own pages.")

    google = _google_context(item)
    cached = _cached(db, user.id, url)
    # Plain page check: any recent result for this URL will do.
    # "Why not indexed?": only reuse a result made with the same Google status; a page-check
    # result (no Google status) or one from before Google's status changed is stale.
    if cached and (google is None or _same_google_status(cached.google, google)):
        return cached, True

    llm = get_llm()
    cost = settings.CREDIT_COST_AI_AUDIT if llm else 0
    if cost and user.credits < cost:
        raise InsufficientCredits(f"Balance {user.credits}, needed {cost}")  # before fetching anything

    facts = page_facts.collect(url)
    if cost:
        change_credits(db, user.id, -cost, CreditReason.AI_AUDIT, note=f"AI page check: {url[:150]}")
        db.commit()  # raises InsufficientCredits before this if balance is too low

    source = "rules"
    result = analysis.rules_analysis(facts, google)
    if llm:
        try:
            result = analysis.llm_analysis(llm, facts, google)
            source = "llm"
        except Exception as e:  # LLMError or anything unexpected: never keep the credit
            if isinstance(e, LLMError):
                log.warning("LLM analysis failed for %s: %s", url, e)
            else:
                log.exception("LLM analysis crashed for %s", url)
            if cost:
                change_credits(db, user.id, cost, CreditReason.REFUND, note="Refund: AI check failed")
                cost = 0

    audit = PageAudit(
        user_id=user.id,
        url=url,
        url_item_id=item.id if item else None,
        facts=facts,
        google=_jsonable(google),
        analysis=result,
        source=source,
        credits_charged=cost,
    )
    db.add(audit)
    db.commit()
    db.refresh(audit)
    return audit, False


def _jsonable(d: dict | None) -> dict | None:
    if d is None:
        return None
    return {k: (v.isoformat() if isinstance(v, datetime) else v) for k, v in d.items()}


def list_audits(db: Session, user_id: int, limit: int) -> list[PageAudit]:
    return list(
        db.scalars(
            select(PageAudit).where(PageAudit.user_id == user_id).order_by(PageAudit.id.desc()).limit(limit)
        )
    )
