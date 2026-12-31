import logging

import numpy as np
from fastapi import APIRouter, Body, Depends, HTTPException, Response
from sqlalchemy.orm import Session

from app.api import schemas as s
from app.api.common import owned_interview
from app.database import get_db
from app.deps import get_current_user
from app.limits import ai_call
from app.models import PracticeQuestion, User
from app.services import practice, speech, stt

router = APIRouter(prefix="/practice", tags=["practice"])
log = logging.getLogger("uvicorn.error")
MAX_ANSWER_SECONDS = 180
MAX_SAVED = 500


def _out(db: Session, q: PracticeQuestion, strategies: dict | None = None) -> s.PracticeQuestionOut:
    known = practice.strategies(db, [q]) if strategies is None else strategies
    return s.PracticeQuestionOut(
        id=q.id, question=q.question, job_role=q.job_role, status=q.status.value, bookmarked=q.bookmark is not None,
        score=q.score, feedback=q.feedback, previous_answer=q.previous_answer, strategy=known[q.id], interview_id=q.interview_id,
        attempts=[s.Attempt.model_validate(a, from_attributes=True) for a in q.attempts], created_at=q.created_at,
    )


def _owned(question_id: str, user: User = Depends(get_current_user), db: Session = Depends(get_db)) -> PracticeQuestion:
    q = db.query(PracticeQuestion).filter(PracticeQuestion.id == question_id, PracticeQuestion.user_id == user.id).first()
    if not q:
        raise HTTPException(404, "Question not found")
    return q


@router.get("")
def questions(user: User = Depends(get_current_user), db: Session = Depends(get_db)) -> list[s.PracticeQuestionOut]:
    rows = db.query(PracticeQuestion).filter(PracticeQuestion.user_id == user.id).order_by(PracticeQuestion.created_at.desc()).all()
    strategies = practice.strategies(db, rows)
    return [_out(db, q, strategies) for q in rows]


@router.post("", status_code=201)
def save_question(body: s.PracticeIn, user: User = Depends(get_current_user), db: Session = Depends(get_db)) -> s.PracticeQuestionOut:
    """Saves a question and bookmarks it. Saving the same one again gives the one you have."""
    interview = owned_interview(db, user, body.interview_id) if body.interview_id else None
    mine = db.query(PracticeQuestion).filter(PracticeQuestion.user_id == user.id).all()
    q = next((q for q in mine if practice._same(q.question) == practice._same(body.question)), None)
    if q is None:
        if len(mine) >= MAX_SAVED:
            raise HTTPException(400, f"You have {MAX_SAVED} saved questions, which is the most. Remove some first.")
        q = PracticeQuestion(user_id=user.id, question=body.question, job_role=body.job_role or (interview.job_role if interview else None),
                             interview_id=interview.id if interview else None)
        db.add(q)
        db.flush()
    practice.set_bookmark(db, q, True)
    return _out(db, q)


@router.post("/{question_id}/bookmark")
def bookmark(body: s.BookmarkIn, q: PracticeQuestion = Depends(_owned), db: Session = Depends(get_db)) -> s.PracticeQuestionOut:
    practice.set_bookmark(db, q, body.on)
    return _out(db, q)


@router.delete("/{question_id}")
def remove(q: PracticeQuestion = Depends(_owned), db: Session = Depends(get_db)) -> s.Ok:
    db.delete(q)
    db.commit()
    return s.Ok()


@router.post("/{question_id}/attempts", status_code=201, dependencies=[Depends(ai_call)])
def attempt(body: s.AnswerIn, q: PracticeQuestion = Depends(_owned), db: Session = Depends(get_db)) -> s.Attempt:
    try:
        result = practice.judge(q, body.answer)
    except Exception:
        log.exception("practice feedback")
        raise HTTPException(503, "The feedback couldn't be written. Check that Ollama is running, then try again.")
    return s.Attempt.model_validate(practice.add_attempt(db, q, body.answer, result), from_attributes=True)


@router.get("/{question_id}/audio", dependencies=[Depends(ai_call)], response_class=Response, responses={200: {"content": {"audio/wav": {}}}})
def read_aloud(q: PracticeQuestion = Depends(_owned)) -> Response:
    return Response(speech.speak(q.question).wav, media_type="audio/wav", headers={"Cache-Control": "private, max-age=86400"})


@router.post("/transcribe", dependencies=[Depends(ai_call)])
def transcribe(audio: bytes = Body(media_type="application/octet-stream"), user: User = Depends(get_current_user)) -> s.Heard:
    """A spoken answer as text. Takes 16 kHz, 16-bit mono sound, which isn't kept."""
    if len(audio) > MAX_ANSWER_SECONDS * 32000 or len(audio) % 2:
        raise HTTPException(413, f"Keep an answer under {MAX_ANSWER_SECONDS // 60} minutes.")
    samples = np.frombuffer(audio, dtype="<i2").astype(np.float32) / 32768
    return s.Heard(text=stt.transcribe_samples(samples))
