"""The questions worth another try: which ones are saved, and feedback on a new answer."""
from app.models.interview_evaluation import InterviewEvaluation
from app.models.practice_question import PracticeAttempt, PracticeCategory, PracticeQuestion, PracticeStatus
from app.models.question_bookmark import QuestionBookmark
from app.services import strategy
from app.services.eval_parse import _extract_json, _to_score

WEAK = 70          # an answer below this is saved for practice
GOOD = 75          # a new answer from here on counts as learned
NO_ANSWER = 15

SCHEMA = {
    "type": "object",
    "properties": {
        "good": {"type": "string"}, "missing": {"type": "string"}, "stronger": {"type": "string"},
        "score": {"type": "integer", "minimum": 0, "maximum": 100},
    },
    "required": ["good", "missing", "stronger", "score"],
}
COACH = """You are an interview coach. Someone is practising one interview question{role}. Judge only what they said, honestly and in plain words, speaking to them as "you".

Reply as JSON:
- "good": one sentence on what works in this answer. If nothing does, say so kindly.
- "missing": one or two sentences on the most important thing that is missing or wrong.
- "stronger": a better version of THEIR answer, 2 to 4 sentences, in the first person, as they could say it out loud. Use only facts they gave. Where a fact is needed that they didn't give, write it in square brackets, like [your number].
- "score": 0-39 weak or no real answer, 40-59 vague, 60-74 acceptable, 75-89 strong and specific, 90-100 exceptional."""


def _same(text: str) -> str:
    return " ".join("".join(c if c.isalnum() else " " for c in text.lower()).split())


def save_weak_answers(db, interview, feedback: list) -> int:
    """Called when a report is written. Writing a report again replaces its questions, except
    the ones somebody has already worked on or bookmarked. The caller commits."""
    mine = db.query(PracticeQuestion).filter(PracticeQuestion.user_id == interview.user_id)
    for old in mine.filter(PracticeQuestion.interview_id == interview.id):
        if not old.attempts and not old.bookmark:
            db.delete(old)
    db.flush()
    known = {_same(q.question) for q in mine}
    saved = 0
    for item in feedback:
        score, question = item["score"], item["question"]
        if score is None or score >= WEAK or len(question) < 8 or _same(question) in known:
            continue
        known.add(_same(question))
        db.add(PracticeQuestion(
            user_id=interview.user_id, interview_id=interview.id, job_role=interview.job_role, question=question,
            previous_answer=item["answer_summary"] or None, feedback=item["feedback"] or None, score=score,
            category=PracticeCategory.UNANSWERED if score <= NO_ANSWER else PracticeCategory.WEAK_ANSWER,
        ))
        saved += 1
    return saved


def strategies(db, questions: list) -> dict:
    """Question id -> how to approach it: the one in its report, with cues, or the plain flow."""
    reports = {q.interview_id for q in questions if q.interview_id}
    rows = db.query(InterviewEvaluation).filter(InterviewEvaluation.interview_id.in_(reports)) if reports else ()
    known = {(ev.interview_id, _same(f["question"])): f["strategy"] for ev in rows for f in ev.question_feedback or [] if f.get("strategy")}
    return {q.id: known.get((q.interview_id, _same(q.question))) or strategy.plain(q.question) for q in questions}


def forget_interview(db, interview_id: str) -> None:
    """Deleting an interview takes its questions along. Ones somebody worked on or bookmarked
    stay, without what was said in the interview."""
    for q in db.query(PracticeQuestion).filter(PracticeQuestion.interview_id == interview_id):
        if q.attempts or q.bookmark:
            q.interview_id = q.message_id = q.previous_answer = q.feedback = None
        else:
            db.delete(q)
    db.flush()


def set_bookmark(db, question: PracticeQuestion, on: bool) -> None:
    if on and not question.bookmark:
        question.bookmark = QuestionBookmark(user_id=question.user_id)
    elif not on:
        question.bookmark = None
    db.commit()


def read_feedback(raw: str) -> dict:
    """Checks the model's reply. ValueError if it can't be used."""
    data = _extract_json(raw)
    score = _to_score(data.get("score"))
    texts = {k: " ".join(str(data.get(k) or "").split())[:900] for k in ("good", "missing", "stronger")}
    if score is None or not texts["missing"] and not texts["good"]:
        raise ValueError("The feedback was incomplete.")
    return {"score": score, **texts}


def judge(question: PracticeQuestion, answer: str) -> dict:
    from app.services.evaluation import _call_ollama

    messages = [
        {"role": "system", "content": COACH.format(role=f" for the role of {question.job_role}" if question.job_role else "")},
        {"role": "user", "content": f"Question: {question.question}\n\nTheir answer: {answer}"},
    ]
    for last in (False, True):
        try:
            result = read_feedback(_call_ollama(messages, SCHEMA, 420))
            break
        except ValueError:
            if last:
                raise
    # A few words can't be a strong answer, whatever the model thinks of them.
    if len(answer.split()) < 8:
        result["score"] = min(result["score"], 35)
    return result


def add_attempt(db, question: PracticeQuestion, answer: str, result: dict) -> PracticeAttempt:
    attempt = PracticeAttempt(answer=answer, **result)
    question.attempts.append(attempt)
    if question.status != PracticeStatus.COMPLETED:
        question.status = PracticeStatus.COMPLETED if result["score"] >= GOOD else PracticeStatus.PRACTICING
    db.commit()
    return attempt
