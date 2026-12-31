"""
Writes the AI interviewer's performance report after an interview ends.

The report is generated in the background (a local model on CPU takes roughly
1-3 minutes) and stored in `interview_evaluations`, so it shows up on the
report page and feeds the user's dashboard analytics.
"""
import logging
import threading

import httpx

from app.clock import utcnow
from app.config import settings
from app.database import SessionLocal
from app.models.interview import Interview
from app.models.interview_message import InterviewMessage, Speaker
from app.models.interview_evaluation import InterviewEvaluation
from app.services.eval_parse import build_eval_messages, format_transcript, parse_evaluation
from app.services import marking, practice, strategy
from app.services.metrics import compute_speaking_metrics, is_real_answer

log = logging.getLogger("uvicorn.error")

_running = set()
_lock = threading.Lock()


def ensure_pending_evaluation(db, interview) -> InterviewEvaluation:
    ev = db.query(InterviewEvaluation).filter(InterviewEvaluation.interview_id == interview.id).first()
    if ev is None:
        ev = InterviewEvaluation(interview_id=interview.id, user_id=interview.user_id, status="PENDING")
        db.add(ev)
        db.commit()
        db.refresh(ev)
    return ev


def reset_for_retry(db, interview) -> None:
    ev = ensure_pending_evaluation(db, interview)
    ev.status = "PENDING"
    ev.error = None
    db.commit()


def _call_ollama(messages: list, form: str | dict = "json", max_words: int = 1100, temperature: float = 0.3) -> str:
    """`form` is "json", or a JSON schema the reply has to follow."""
    model = settings.ollama_eval_model or settings.ollama_model
    payload = {
        "model": model,
        "messages": messages,
        "stream": False,
        "format": form,
        "keep_alive": "30m",
        "options": {"temperature": temperature, "num_ctx": settings.llm_context, "num_predict": max_words},
    }
    try:
        with httpx.Client(timeout=httpx.Timeout(900.0, connect=10.0)) as client:
            response = client.post(f"{settings.ollama_host}/api/chat", json=payload)
    except httpx.ConnectError:
        raise RuntimeError(f"Couldn't reach Ollama at {settings.ollama_host}. Is it running?")
    if response.status_code >= 400:
        raise RuntimeError(f"Ollama error ({response.status_code}): {response.text[:300]}")
    return (response.json().get("message") or {}).get("content", "")


def ask_json(messages: list, form: dict, max_words: int, temperature: float) -> str:
    return _call_ollama(messages, form, max_words, temperature)


def is_running(interview_id: str) -> bool:
    with _lock:
        return interview_id in _running


def _mark(role: str, pairs) -> tuple[list, list]:
    """Notes about every answer. Empty if the model's notes are unusable: then the report
    keeps the model's own scores, which is better than no report."""
    answers = marking.question_answers(pairs)
    notes = []
    try:
        for i in range(0, len(answers), marking.BATCH):
            batch = answers[i:i + marking.BATCH]
            raw = _call_ollama(marking.build_messages(role, batch), marking.reply_schema(len(batch)), 500, 0.0)
            notes += marking.read_notes(raw, batch)
    except ValueError as e:
        log.warning(f"Marking was unusable, keeping the model's own scores: {e}")
        return answers, []
    return answers, notes


def write_report(role, level, interview_type, minutes, status, metrics, pairs) -> dict:
    """The whole report for a transcript. Used by the app and by evals/run.py."""
    answers, notes = _mark(role, pairs)
    prompt = build_eval_messages(role, level, interview_type, minutes, status, metrics, format_transcript(pairs),
                                 marking.for_the_writer(answers, notes))
    last_error = None
    for attempt in range(2):
        raw = _call_ollama(prompt)
        try:
            result = parse_evaluation(raw)
            return marking.apply(result, answers, notes) if notes else result
        except ValueError as e:
            last_error = e
            log.warning(f"Evaluation attempt {attempt + 1} was unusable: {e}")
            prompt = prompt + [
                {"role": "assistant", "content": raw[:2000]},
                {"role": "user", "content": "That was not valid. Reply with ONLY the JSON object described above."},
            ]
    raise RuntimeError(f"The model's report couldn't be read ({last_error}).")


def _evaluate(db, interview_id: str) -> None:
    interview = db.get(Interview, interview_id)
    ev = db.query(InterviewEvaluation).filter(InterviewEvaluation.interview_id == interview_id).first()
    if interview is None or ev is None:
        return

    messages = (
        db.query(InterviewMessage)
        .filter(InterviewMessage.interview_id == interview_id)
        .order_by(InterviewMessage.sequence_number)
        .all()
    )
    pairs = [(m.speaker.value, m.content) for m in messages]
    answers = [text for who, text in pairs if who == "USER"]
    metrics = compute_speaking_metrics(answers)
    ev.speaking_metrics = metrics

    if not any(is_real_answer(a) for a in answers):
        ev.status = "SKIPPED"
        ev.summary = "No spoken answers were recorded, so there was nothing to evaluate."
        ev.overall_score = None
        db.commit()
        return

    result = write_report(
        interview.job_role, interview.experience_level, interview.interview_type.value.title(),
        interview.duration // 60, interview.status.value, metrics, pairs,
    )

    ev.status = "COMPLETED"
    ev.error = None
    ev.overall_score = result["overall_score"]
    ev.category_scores = result["category_scores"]
    ev.summary = result["summary"]
    ev.strengths = result["strengths"]
    ev.weaknesses = result["weaknesses"]
    ev.improvement_tips = result["improvement_tips"]
    ev.question_feedback = result["question_feedback"]
    ev.model_used = settings.ollama_eval_model or settings.ollama_model
    ev.updated_at = utcnow()

    # Mirror the headline results onto the interview row (columns already exist).
    interview.overall_score = result["overall_score"]
    interview.category_scores = result["category_scores"]
    interview.strengths = result["strengths"]
    interview.improvement_areas = result["weaknesses"]
    interview.conversation_summary = result["summary"]
    practice.save_weak_answers(db, interview, result["question_feedback"])
    db.commit()


def _add_cues(db, interview_id: str) -> None:
    """The report can already be read; this adds the model's cues to its strategies. Without
    them the strategies are still complete, so a failure here is only logged."""
    interview = db.get(Interview, interview_id)
    ev = db.query(InterviewEvaluation).filter(InterviewEvaluation.interview_id == interview_id).first()
    if interview is None or ev is None or ev.status != "COMPLETED" or not ev.question_feedback:
        return
    try:
        ev.question_feedback = strategy.add(interview.job_role, ev.question_feedback, lambda *a: ask_json(*a, 0.2))
        db.commit()
    except Exception as e:
        db.rollback()
        log.warning(f"No cues for this report: {type(e).__name__}: {e}")


def run_evaluation(interview_id: str) -> None:
    """Background job: safe to call more than once (duplicates are ignored)."""
    with _lock:
        if interview_id in _running:
            return
        _running.add(interview_id)
    db = SessionLocal()
    try:
        _evaluate(db, interview_id)
        _add_cues(db, interview_id)
    except Exception as e:
        log.exception("Evaluation failed")
        db.rollback()
        ev = db.query(InterviewEvaluation).filter(InterviewEvaluation.interview_id == interview_id).first()
        if ev is not None:
            ev.status = "FAILED"
            ev.error = f"{type(e).__name__}: {e}"[:500]
            db.commit()
    finally:
        db.close()
        with _lock:
            _running.discard(interview_id)


def resume_unfinished() -> int:
    """Finish reports left on PENDING by a restart, one at a time. Returns how many."""
    db = SessionLocal()
    try:
        ids = [
            row.interview_id
            for row in db.query(InterviewEvaluation)
            .filter(InterviewEvaluation.status == "PENDING")
            .order_by(InterviewEvaluation.created_at)
        ]
    finally:
        db.close()
    for interview_id in ids:
        run_evaluation(interview_id)
    return len(ids)
