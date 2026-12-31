from typing import Literal

from fastapi import APIRouter, Depends, Request
from sqlalchemy.orm import Session

from app.api import schemas as s
from app.api.common import skills_out, tz_offset
from app.database import get_db
from app.deps import get_current_user
from app.models import Interview, InterviewEvaluation, User
from app.services.analytics import summarize

router = APIRouter(tags=["dashboard"])


def _row(i: Interview, ev: InterviewEvaluation | None) -> dict:
    done = ev is not None and ev.status == "COMPLETED"
    return {
        "id": i.id, "job_role": i.job_role, "interview_type": i.interview_type.value, "status": i.status.value,
        "when": i.started_at or i.created_at, "actual_duration": i.actual_duration, "eval_status": ev.status if ev else None,
        "overall_score": ev.overall_score if done else None, "category_scores": (ev.category_scores or {}) if done else {},
        "strengths": (ev.strengths or []) if done else [], "weaknesses": (ev.weaknesses or []) if done else [],
        "tips": (ev.improvement_tips or []) if done else [],
    }


@router.get("/dashboard")
def dashboard(
    request: Request, status: Literal["all", "completed", "quit", "expired"] = "all",
    user: User = Depends(get_current_user), db: Session = Depends(get_db),
) -> s.Dashboard:
    evaluations = {e.interview_id: e for e in db.query(InterviewEvaluation).filter(InterviewEvaluation.user_id == user.id)}
    rows = [_row(i, evaluations.get(i.id)) for i in db.query(Interview).filter(Interview.user_id == user.id)]
    d = summarize(rows, tz_offset_minutes=tz_offset(request), status_filter=status)
    averages = {c["key"]: c["avg"] for c in d["categories"]}
    judged = sorted((r for r in rows if r["category_scores"]), key=lambda r: r["when"])
    latest = judged[-1]["category_scores"] if len(judged) > 1 else None
    insights = d["insights"]
    return s.Dashboard(
        has_data=bool(rows), given=d["totals"]["given"], completed=d["totals"]["completed"], minutes_total=d["minutes_total"],
        average=d["scores"]["avg"], best=d["scores"]["best"], latest=d["scores"]["latest"], trend=d["scores"]["trend"],
        streak=d["activity"]["streak"], week_interviews=d["activity"]["week_interviews"], days=d["activity"]["days"],
        scores=d["score_history"], skills=skills_out(averages, latest), focus=insights["focus_plan"],
        strengths=insights["strength_chips"], themes=insights["themes"], roles=d["roles"],
        history=[{**row, "eval_status": row["eval_status"] or "NONE"} for row in d["history"]],
    )
