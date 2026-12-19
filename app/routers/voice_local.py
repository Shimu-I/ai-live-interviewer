import base64
import json
import logging
import tempfile
from datetime import datetime
from pathlib import Path

from fastapi import APIRouter, Depends, UploadFile, File, HTTPException, Response
from fastapi.responses import StreamingResponse
from pydantic import BaseModel
from sqlalchemy import func
from sqlalchemy.orm import Session
from starlette.concurrency import run_in_threadpool

from app.database import get_db, SessionLocal
from app.deps import get_current_user
from app.models.user import User
from app.models.interview import Interview, InterviewStatus
from app.models.interview_message import InterviewMessage, Speaker
from app.services.llm import stream_sentences, LLMError
from app.services.prompt_builder import build_instructions
from app.services.stt import transcribe_audio
from app.services.text_utils import INTERRUPT_TEXTS, pick_interrupt
from app.services.timing import remaining_seconds, time_note, is_wrap_up
from app.services.tts import synthesize_speech

router = APIRouter()
log = logging.getLogger("uvicorn.error")

ENDED = (InterviewStatus.COMPLETED, InterviewStatus.QUIT, InterviewStatus.TIME_EXPIRED)


def _get_owned_interview(interview_id: str, user: User, db: Session) -> Interview:
    interview = (
        db.query(Interview)
        .filter(Interview.id == interview_id, Interview.user_id == user.id)
        .first()
    )
    if not interview:
        raise HTTPException(status_code=404, detail="Interview not found")
    if interview.status in ENDED:
        raise HTTPException(status_code=400, detail="This interview has already ended.")
    return interview


def _save_message(db: Session, interview_id: str, speaker: Speaker, content: str) -> None:
    seq = (
        db.query(func.coalesce(func.max(InterviewMessage.sequence_number), 0))
        .filter(InterviewMessage.interview_id == interview_id)
        .scalar() or 0
    ) + 1
    db.add(InterviewMessage(interview_id=interview_id, speaker=speaker, content=content, sequence_number=seq))


def _event(**data) -> str:
    return json.dumps(data) + "\n"


@router.post("/api/interviews/{interview_id}/ai-turn")
async def ai_turn(
    interview_id: str,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """
    Streams the interviewer's next turn as newline-delimited JSON. Each
    `sentence` event carries the sentence text plus its spoken audio (base64
    WAV), so the browser can start talking after the first sentence while the
    rest is still being written. Ends with a `done` event (or an `error`).
    """
    interview = _get_owned_interview(interview_id, user, db)

    rows = (
        db.query(InterviewMessage)
        .filter(InterviewMessage.interview_id == interview.id)
        .order_by(InterviewMessage.sequence_number)
        .all()
    )
    history = [
        {"role": "assistant" if m.speaker == Speaker.AI else "user", "content": m.content}
        for m in rows
    ]
    remaining = remaining_seconds(interview.started_at, interview.duration)
    system_prompt = build_instructions(interview) + "\n\n" + time_note(remaining, interview.duration)
    wrap_up = is_wrap_up(remaining, interview.duration)
    iid = interview.id

    async def event_stream():
        spoken = []
        saved = False

        def save_once():
            # Own session: the request's session is already closed by the time
            # a streaming response runs. Also called if the browser interrupts
            # mid-turn, so the sentences that were delivered still get saved.
            nonlocal saved
            text = " ".join(spoken).strip()
            if saved or not text:
                return
            saved = True
            session = SessionLocal()
            try:
                _save_message(session, iid, Speaker.AI, text)
                itv = session.get(Interview, iid)
                if itv is not None and itv.status == InterviewStatus.CREATED:
                    itv.status = InterviewStatus.ACTIVE
                    itv.started_at = datetime.utcnow()
                session.commit()
            finally:
                session.close()

        try:
            async for sentence in stream_sentences(system_prompt, history):
                audio = await run_in_threadpool(synthesize_speech, sentence)
                spoken.append(sentence)
                yield _event(type="sentence", text=sentence, audio=base64.b64encode(audio).decode("ascii"))
            if not spoken:
                raise LLMError("The model returned an empty reply.")
            save_once()
            yield _event(type="done", text=" ".join(spoken), wrap_up=wrap_up)
        except (LLMError, HTTPException) as e:
            detail = e.detail if isinstance(e, HTTPException) else str(e)
            yield _event(type="error", detail=detail)
        except Exception as e:
            log.exception("ai-turn failed")
            yield _event(type="error", detail=f"{type(e).__name__}: {e}")
        finally:
            save_once()

    return StreamingResponse(
        event_stream(),
        media_type="application/x-ndjson",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )


async def _transcribe_upload(audio: UploadFile, fast: bool) -> str:
    data = await audio.read()
    suffix = Path(audio.filename or "answer.webm").suffix or ".webm"
    with tempfile.NamedTemporaryFile(suffix=suffix, delete=False) as tmp:
        tmp.write(data)
        tmp_path = tmp.name
    try:
        return await run_in_threadpool(transcribe_audio, tmp_path, fast)
    finally:
        Path(tmp_path).unlink(missing_ok=True)


@router.post("/api/interviews/{interview_id}/user-turn")
async def user_turn(
    interview_id: str,
    audio: UploadFile = File(...),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Final, accurate transcript of the candidate's answer. Saved to the interview."""
    interview = _get_owned_interview(interview_id, user, db)

    data = await audio.read()
    if len(data) < 1500:
        raise HTTPException(
            status_code=400,
            detail="The recording was empty or too short. Click Start answering, speak for a few seconds, then click Stop.",
        )
    await audio.seek(0)

    text = await _transcribe_upload(audio, fast=False) or "(no speech detected)"
    _save_message(db, interview.id, Speaker.USER, text)
    db.commit()
    return {"text": text}


@router.post("/api/interviews/{interview_id}/partial-transcript")
async def partial_transcript(
    interview_id: str,
    audio: UploadFile = File(...),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Quick draft transcript of the recording so far, for the live
    words-as-you-speak display. Not saved; failures just return no text."""
    _get_owned_interview(interview_id, user, db)
    try:
        return {"text": await _transcribe_upload(audio, fast=True)}
    except HTTPException as e:
        log.warning(f"partial transcript skipped: {e.detail}")
        return {"text": ""}


class InterruptIn(BaseModel):
    kind: str  # "wrap_up", "closing" or "time_up"


@router.post("/api/interviews/{interview_id}/interrupt")
async def interrupt(
    interview_id: str,
    body: InterruptIn,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """The interviewer cuts in with a fixed phrase: 'time is almost up, let's wrap up' (wrap_up),
    'thank you, we're out of time' after the candidate finished their last answer (closing), or
    'sorry, we're out of time' when nothing was in progress (time_up). Saved to the transcript;
    returns spoken audio."""
    interview = _get_owned_interview(interview_id, user, db)
    if body.kind not in INTERRUPT_TEXTS:
        raise HTTPException(status_code=400, detail="Unknown interruption type.")

    text = pick_interrupt(body.kind)
    audio = await run_in_threadpool(synthesize_speech, text)
    _save_message(db, interview.id, Speaker.AI, text)
    db.commit()

    return Response(
        content=audio,
        media_type="audio/wav",
        headers={"X-AI-Text-Base64": base64.b64encode(text.encode("utf-8")).decode("ascii")},
    )
