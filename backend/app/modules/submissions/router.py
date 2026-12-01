import csv
import io
import logging

from fastapi import APIRouter, Depends, HTTPException, Query, status
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import get_current_user, get_verified_user
from app.core.schemas import Page
from app.checkers.registry import serper_checker
from app.core.permissions import Permission
from app.engines.registry import ENGINES
from app.modules.credits.service import InsufficientCredits
from app.modules.submissions import index_checks, service
from app.modules.submissions.schemas import (
    EngineInfo,
    IndexCheckStatus,
    RecheckOut,
    StatsOut,
    SubmissionCreateIn,
    SubmissionCreateOut,
    SubmissionDetailOut,
    SubmissionOut,
)
from app.modules.users.models import User

log = logging.getLogger(__name__)
router = APIRouter(prefix="/submissions", tags=["submissions"])


@router.get("/engines", response_model=list[EngineInfo])
def engines(user: User = Depends(get_current_user)):
    return [
        EngineInfo(
            name=e.name, label=e.label, cost_per_url=e.cost_per_url,
            allowed=user.has_permission(e.permission),
        )
        for e in ENGINES.values()
    ]


@router.get("/index-check-status", response_model=IndexCheckStatus)
def index_check_status(user: User = Depends(get_current_user)):
    return IndexCheckStatus(
        serper_enabled=serper_checker() is not None,
        allowed=user.has_permission(Permission.INDEX_CHECK),
        days=index_checks.check_days(),
    )


@router.get("/stats", response_model=StatsOut)
def stats(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return service.stats(db, user.id)


@router.post("", response_model=SubmissionCreateOut, status_code=status.HTTP_201_CREATED)
def create(
    body: SubmissionCreateIn, user: User = Depends(get_verified_user), db: Session = Depends(get_db)
):
    try:
        sub, rejected = service.create_submission(db, user, body.engine, body.urls)
    except service.SubmissionRejected as e:
        raise HTTPException(
            status.HTTP_422_UNPROCESSABLE_ENTITY,
            {"message": str(e), "rejected": [r.model_dump() for r in e.rejected]},
        ) from None
    except InsufficientCredits:
        db.rollback()
        raise HTTPException(status.HTTP_402_PAYMENT_REQUIRED, "Not enough credits") from None

    from app.workers.tasks import process_submission  # avoid import cycle at module load

    try:
        process_submission.delay(sub.id)
    except Exception:
        log.exception("Could not enqueue submission %s", sub.id)
        service.fail_whole_submission(db, sub, "Queue unavailable, please try again")
    db.refresh(sub)
    return SubmissionCreateOut(submission=sub, rejected=rejected)


@router.get("", response_model=Page[SubmissionOut])
def list_submissions(
    limit: int = Query(20, ge=1, le=100),
    offset: int = Query(0, ge=0),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    items, total = service.list_submissions(db, user.id, limit, offset)
    return Page(items=items, total=total, limit=limit, offset=offset)


@router.get("/{submission_id}", response_model=SubmissionDetailOut)
def get_submission(
    submission_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)
):
    sub = service.get_submission(db, user.id, submission_id)
    if sub is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Submission not found")
    sub.index_checker = index_checks.checker_label(db, sub)  # plain attribute, read by schema
    return sub


@router.post("/{submission_id}/recheck", response_model=RecheckOut)
def recheck(
    submission_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)
):
    """'Check now' for URLs not yet indexed. Each URL at most once per hour."""
    if not user.has_permission(Permission.INDEX_CHECK):
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Index checks are not enabled for your account")
    sub = service.get_submission(db, user.id, submission_id)
    if sub is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Submission not found")
    if index_checks.checker_label(db, sub) is None:
        raise HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE, "Index checking is not configured")
    queued = index_checks.request_recheck(db, sub)
    if queued:
        from app.workers.tasks import run_index_checks

        try:
            run_index_checks.delay()
        except Exception:
            log.exception("Could not enqueue index check")  # beat will pick them up anyway
    return RecheckOut(queued=queued)


CSV_COLUMNS = [
    "url", "submit_status", "submit_error", "submitted_at", "index_status", "index_detail",
    "index_source", "last_crawl_at", "last_checked_at", "check_count",
]


def _csv_safe(value) -> str:
    """Stop spreadsheet formula injection (cells starting with = + - @ run as formulas)."""
    text = "" if value is None else str(value)
    return "'" + text if text[:1] in ("=", "+", "-", "@", "\t", "\r") else text


@router.get("/{submission_id}/export.csv")
def export_csv(
    submission_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)
):
    sub = service.get_submission(db, user.id, submission_id)
    if sub is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Submission not found")
    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(CSV_COLUMNS)
    for item in sub.urls:
        writer.writerow([_csv_safe(getattr(item, c)) for c in CSV_COLUMNS])
    return StreamingResponse(
        iter([buf.getvalue()]),
        media_type="text/csv",
        headers={"Content-Disposition": f'attachment; filename="submission-{sub.id}.csv"'},
    )
