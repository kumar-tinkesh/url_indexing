from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import get_current_user
from app.core.urls import InvalidURL, normalize_url, url_host
from app.modules.activity import service
from app.modules.activity.models import EventLevel
from app.modules.activity.schemas import (
    EventOut,
    EventPage,
    TrackedOut,
    UrlDetailOut,
    UrlLinks,
    UrlSubmissionOut,
)
from app.modules.autoindex.models import TrackedUrl
from app.modules.sites.models import Site
from app.modules.submissions.models import IndexStatus, Submission, UrlItem
from app.modules.users.models import User

router = APIRouter(prefix="/activity", tags=["activity"])

URL_EVENTS_LIMIT = 500


@router.get("", response_model=EventPage)
def list_activity(
    site_id: int | None = None,
    site_only: bool = False,
    level: EventLevel | None = None,
    before_id: int | None = None,
    limit: int = Query(30, ge=1, le=100),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Activity feed, newest first. Filter by site, site-level events only, or level."""
    rows, total = service.list_events(
        db, user.id, site_id=site_id, site_only=site_only, level=level,
        before_id=before_id, limit=limit,
    )
    more = len(rows) == limit
    return EventPage(
        items=[EventOut.model_validate(r) for r in rows],
        total=total,
        next_before_id=rows[-1].id if rows and more else None,
    )


def _best_index_status(items: list[UrlItem]) -> str:
    checked = [i for i in items if i.last_checked_at]
    if any(i.index_status == IndexStatus.INDEXED for i in checked):
        return IndexStatus.INDEXED
    if checked:
        return max(checked, key=lambda i: i.last_checked_at).index_status
    return IndexStatus.UNKNOWN


@router.get("/url", response_model=UrlDetailOut)
def url_detail(
    url: str = Query(min_length=1, max_length=2048),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Everything known about one URL: submissions per engine, sitemap tracking, timeline."""
    try:
        url = normalize_url(url)
    except InvalidURL as e:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, str(e)) from None

    site = db.scalar(select(Site).where(Site.user_id == user.id, Site.domain == url_host(url)))
    rows = db.execute(
        select(UrlItem, Submission.engine)
        .join(Submission, UrlItem.submission_id == Submission.id)
        .where(Submission.user_id == user.id, UrlItem.url == url)
        .order_by(UrlItem.id.desc())
        .limit(50)
    ).all()
    tracked = (
        db.scalar(select(TrackedUrl).where(TrackedUrl.site_id == site.id, TrackedUrl.url == url))
        if site
        else None
    )
    events, _ = service.list_events(db, user.id, url=url, limit=URL_EVENTS_LIMIT)
    if not rows and tracked is None and not events:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Nothing recorded for this URL yet")

    items = [r[0] for r in rows]
    prop = site.google_property if site else None
    return UrlDetailOut(
        url=url,
        site_id=site.id if site else None,
        site_domain=site.domain if site else None,
        index_status=_best_index_status(items),
        tracked=TrackedOut.model_validate(tracked) if tracked else None,
        submissions=[
            UrlSubmissionOut(
                url_item_id=i.id,
                submission_id=i.submission_id,
                engine=engine,
                submit_status=i.submit_status,
                submit_error=i.submit_error,
                submitted_at=i.submitted_at,
                index_status=i.index_status,
                index_detail=i.index_detail,
                last_checked_at=i.last_checked_at,
                next_check_at=i.next_check_at,
            )
            for i, engine in rows
        ],
        links=UrlLinks(
            page=url,
            gsc_inspect=service.gsc_inspect_link(prop, url),
            google_search=service.google_search_link(url),
            bing_search=service.bing_search_link(url),
        ),
        events=[EventOut.model_validate(e) for e in reversed(events)],
    )
