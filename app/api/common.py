"""Database look-ups and conversions shared by the API routes."""
from fastapi import HTTPException, Request
from sqlalchemy.orm import Session

from app.api import schemas as s
from app.models import Interview, InterviewEvaluation, InterviewMessage, User
from app.services.eval_parse import CATEGORY_KEYS, CATEGORY_LABELS
from app.services.speech import Interviewer, interviewer


def owned_interview(db: Session, user: User, interview_id: str) -> Interview:
    """Someone else's interview looks exactly like one that doesn't exist."""
    interview = db.query(Interview).filter(Interview.id == interview_id, Interview.user_id == user.id).first()
    if not interview:
        raise HTTPException(404, "Interview not found")
    return interview


def evaluation_of(db: Session, interview_id: str) -> InterviewEvaluation | None:
    return db.query(InterviewEvaluation).filter(InterviewEvaluation.interview_id == interview_id).first()


def messages_of(db: Session, interview_id: str) -> list:
    return (
        db.query(InterviewMessage)
        .filter(InterviewMessage.interview_id == interview_id)
        .order_by(InterviewMessage.sequence_number)
        .all()
    )


def tz_offset(request: Request) -> int:
    """Minutes between the browser's clock and UTC, so "today" means the user's today."""
    try:
        return max(-840, min(840, int(request.headers.get("x-tz-offset", "0"))))
    except ValueError:
        return 0


def interviewer_out(who: Interviewer) -> s.InterviewerOut:
    return s.InterviewerOut(id=who.id, name=who.name, style=who.style)


def interview_out(db: Session, i: Interview) -> s.InterviewOut:
    return s.InterviewOut(
        id=i.id, job_role=i.job_role, experience_level=i.experience_level,
        interview_type=i.interview_type.value, difficulty=i.difficulty.value, seconds=i.duration,
        status=i.status.value, interviewer=interviewer_out(interviewer(i.interviewer)),
        created_at=i.created_at, started_at=i.started_at, actual_seconds=i.actual_duration,
        topics=[*(i.topics_completed or []), *(i.topics_remaining or [])],
        messages=[s.Message(id=m.id, speaker=m.speaker.value, text=m.content) for m in messages_of(db, i.id)],
    )


def skills_out(scores: dict | None, latest: dict | None = None) -> list[s.Skill]:
    return [
        s.Skill(key=k, label=CATEGORY_LABELS[k], score=scores[k], latest=(latest or {}).get(k))
        for k in CATEGORY_KEYS if scores and scores.get(k) is not None
    ]
