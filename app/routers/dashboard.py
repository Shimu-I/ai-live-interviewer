from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, Query, Request
from fastapi.responses import PlainTextResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy.orm import Session

from app.database import get_db
from app.deps import get_current_user
from app.models.user import User
from app.models.interview import Interview
from app.models.interview_message import InterviewMessage
from app.models.interview_evaluation import InterviewEvaluation
from app.services.analytics import (
    STATUS_LABELS, duration_label, score_class, summarize,
)
from app.services.eval_parse import CATEGORY_KEYS, CATEGORY_LABELS
from app.services.evaluation import reset_for_retry, run_evaluation
from app.services.text_utils import slugify
from app.services.transcript_export import to_markdown, to_text

router = APIRouter()
templates = Jinja2Templates(directory="app/templates")
templates.env.globals.update(score_class=score_class, CATEGORY_KEYS=CATEGORY_KEYS, CATEGORY_LABELS=CATEGORY_LABELS)

ENDED = ("COMPLETED", "QUIT", "TIME_EXPIRED")


def _tz_offset(request: Request) -> int:
    """Browser time-zone offset (set as a cookie by app.js), so 'today' and the
    activity chart follow the user's local clock instead of UTC."""
    try:
        return max(-840, min(840, int(request.cookies.get("tz_offset", "0"))))
    except ValueError:
        return 0


def _owned_interview(interview_id: str, user: User, db: Session) -> Interview:
    interview = (
        db.query(Interview)
        .filter(Interview.id == interview_id, Interview.user_id == user.id)
        .first()
    )
    if not interview:
        raise HTTPException(status_code=404, detail="Interview not found")
    return interview


def _evaluation(interview_id: str, db: Session):
    return db.query(InterviewEvaluation).filter(InterviewEvaluation.interview_id == interview_id).first()


def _messages(interview_id: str, db: Session):
    return (
        db.query(InterviewMessage)
        .filter(InterviewMessage.interview_id == interview_id)
        .order_by(InterviewMessage.sequence_number)
        .all()
    )


def _row(interview: Interview, evaluation) -> dict:
    done = evaluation is not None and evaluation.status == "COMPLETED"
    return {
        "id": interview.id,
        "job_role": interview.job_role,
        "interview_type": interview.interview_type.value,
        "status": interview.status.value,
        "when": interview.started_at or interview.created_at,
        "actual_duration": interview.actual_duration,
        "eval_status": evaluation.status if evaluation else None,
        "overall_score": evaluation.overall_score if done else None,
        "category_scores": (evaluation.category_scores or {}) if done else {},
        "strengths": (evaluation.strengths or []) if done else [],
        "weaknesses": (evaluation.weaknesses or []) if done else [],
        "tips": (evaluation.improvement_tips or []) if done else [],
    }


@router.get("/dashboard")
def dashboard(
    request: Request,
    status: str = "all",
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """The signed-in user's own dashboard — every query is filtered by user id."""
    interviews = db.query(Interview).filter(Interview.user_id == user.id).all()
    evaluations = {
        e.interview_id: e
        for e in db.query(InterviewEvaluation).filter(InterviewEvaluation.user_id == user.id).all()
    }
    rows = [_row(i, evaluations.get(i.id)) for i in interviews]
    data = summarize(rows, tz_offset_minutes=_tz_offset(request), status_filter=status)
    return templates.TemplateResponse(
        "dashboard.html", {"request": request, "user": user, "d": data, "status": status}
    )


@router.get("/interviews/{interview_id}/report")
def report(
    interview_id: str,
    request: Request,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    interview = _owned_interview(interview_id, user, db)
    stamp = interview.started_at or interview.created_at
    return templates.TemplateResponse(
        "report.html",
        {
            "request": request,
            "user": user,
            "interview": interview,
            "evaluation": _evaluation(interview.id, db),
            "messages": _messages(interview.id, db),
            "finished": interview.status.value in ENDED,
            "status_label": STATUS_LABELS.get(interview.status.value, interview.status.value),
            "date_label": stamp.strftime("%d %b %Y, %H:%M UTC"),
            "duration_label": duration_label(interview.actual_duration),
        },
    )


@router.get("/api/interviews/{interview_id}/evaluation-status")
def evaluation_status(
    interview_id: str,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    interview = _owned_interview(interview_id, user, db)
    ev = _evaluation(interview.id, db)
    return {
        "status": ev.status if ev else "NONE",
        "overall_score": ev.overall_score if ev else None,
        "error": ev.error if ev else None,
    }


@router.post("/api/interviews/{interview_id}/evaluate")
def retry_evaluation(
    interview_id: str,
    background_tasks: BackgroundTasks,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """(Re)generate the performance report — used by the Retry button."""
    interview = _owned_interview(interview_id, user, db)
    if interview.status.value not in ENDED:
        raise HTTPException(status_code=400, detail="This interview hasn't finished yet.")
    reset_for_retry(db, interview)
    background_tasks.add_task(run_evaluation, interview.id)
    return {"ok": True}


@router.get("/interviews/{interview_id}/download")
def download_transcript(
    interview_id: str,
    fmt: str = Query("md", alias="format"),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    interview = _owned_interview(interview_id, user, db)
    if fmt not in ("md", "txt"):
        raise HTTPException(status_code=400, detail="format must be md or txt")

    stamp = interview.started_at or interview.created_at
    meta = {
        "role": interview.job_role,
        "type": interview.interview_type.value.title(),
        "difficulty": interview.difficulty.value.title(),
        "planned_minutes": interview.duration // 60,
        "date": stamp.strftime("%d %b %Y"),
        "status": STATUS_LABELS.get(interview.status.value, interview.status.value),
    }
    pairs = [(m.speaker.value, m.content) for m in _messages(interview.id, db)]
    body = to_markdown(meta, pairs) if fmt == "md" else to_text(meta, pairs)
    filename = f"interview-{slugify(interview.job_role)}-{stamp.strftime('%Y-%m-%d')}.{fmt}"
    return PlainTextResponse(
        body,
        media_type="text/markdown" if fmt == "md" else "text/plain",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )
