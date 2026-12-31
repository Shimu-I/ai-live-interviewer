"""Starting to end of an interview's life in the database, shared by every route."""
from sqlalchemy import func

from app.clock import utcnow
from app.models.interview import Interview, InterviewStatus
from app.models.interview_message import InterviewMessage, Speaker
from app.services.evaluation import ensure_pending_evaluation

ENDED = (InterviewStatus.COMPLETED, InterviewStatus.QUIT, InterviewStatus.TIME_EXPIRED)


def add_message(db, interview_id: str, speaker: Speaker, content: str) -> InterviewMessage:
    last = (
        db.query(func.coalesce(func.max(InterviewMessage.sequence_number), 0))
        .filter(InterviewMessage.interview_id == interview_id)
        .scalar()
    )
    message = InterviewMessage(
        interview_id=interview_id, speaker=speaker, content=content, sequence_number=(last or 0) + 1
    )
    db.add(message)
    db.commit()
    return message


def finish_interview(db, interview: Interview, status: InterviewStatus, seconds: int | None) -> bool:
    """Marks it finished and queues its report. False if it had already ended."""
    if interview.status in ENDED:
        return False
    interview.status = status
    interview.ended_at = utcnow()
    if seconds is not None:
        interview.actual_duration = max(0, int(seconds))
    db.commit()
    ensure_pending_evaluation(db, interview)
    return True
