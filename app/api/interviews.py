from datetime import timedelta

import httpx
from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, Query, Response
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.api import schemas as s
from app.api.common import evaluation_of, interview_out, interviewer_out, messages_of, owned_interview, skills_out
from app.clock import utcnow
from app.config import settings
from app.database import get_db
from app.deps import get_current_user
from app.limits import ai_call
from app.models import Interview, InterviewEvaluation, User
from app.models.interview import Difficulty, InterviewType
from app.services import practice, prep, speech
from app.services.analytics import STATUS_LABELS
from app.services.evaluation import reset_for_retry, run_evaluation
from app.services.lifecycle import ENDED
from app.services.roles import ROLES
from app.services.text_utils import slugify
from app.services.transcript_export import to_markdown, to_text
from app.voice.director import make_plan

router = APIRouter(tags=["interviews"])


@router.get("/options")
def options() -> s.Options:
    return s.Options(
        roles=[s.RoleOut(id=r.id, title=r.title, group=r.group, blurb=r.blurb) for r in ROLES],
        levels=["Intern", "Junior", "Mid-level", "Senior", "Lead"],
        durations=[5, 10, 15, 20, 30, 45],
        max_minutes=settings.max_interview_duration_seconds // 60,
        interviewers=[interviewer_out(i) for i in speech.INTERVIEWERS],
    )


@router.get("/roles/{role_id}")
def guide(role_id: str) -> s.Guide:
    """Published interview questions for a role. For everyone, also without an account."""
    role = next((r for r in ROLES if r.id == role_id), None)
    if role is None:
        raise HTTPException(404, "No such role")

    def listed(questions):
        return [s.PrepQuestion(short=q.short, question=q.question, points=q.points, source=prep.SOURCES[q.source]._asdict()) for q in questions]
    return s.Guide(id=role.id, title=role.title, group=role.group, blurb=role.blurb, questions=listed(prep.QUESTIONS[role.id]),
                   behavioral=listed(prep.BEHAVIORAL), hr=listed(prep.HR))


@router.get("/health")
def health() -> s.Health:
    try:
        names = [m["name"] for m in httpx.get(f"{settings.ollama_host}/api/tags", timeout=3).json()["models"]]
        have = any(n == settings.ollama_model or n.split(":")[0] == settings.ollama_model for n in names)
        model = s.Check(ok=have, detail=settings.ollama_model if have else f"Run: ollama pull {settings.ollama_model}")
    except (httpx.HTTPError, KeyError, ValueError):
        model = s.Check(ok=False, detail="Ollama isn't running. Start it with: ollama serve")
    try:
        import faster_whisper  # noqa: F401
        hearing = s.Check(ok=True, detail=f"Whisper {settings.whisper_model}")
    except ImportError:
        hearing = s.Check(ok=False, detail="Run: pip install -r requirements.txt")
    natural = speech.engine_name() == "kokoro"
    voice = s.Check(ok=True, detail="Kokoro" if natural else "Piper. For the natural voice run ./scripts/setup-local-ai.sh")
    return s.Health(ready=model.ok and hearing.ok, model=model, hearing=hearing, voice=voice)


@router.get("/interviewers/{interviewer_id}/sample", response_class=Response, responses={200: {"content": {"audio/wav": {}}}})
def voice_sample(interviewer_id: str) -> Response:
    """For everyone, so the start page can play it. Each one is made once and then kept."""
    who = speech.interviewer(interviewer_id)
    if who.id != interviewer_id:
        raise HTTPException(404, "No such interviewer")
    said = speech.speak_cached(f"Hi, I'm {who.name}. I'm looking forward to talking with you.", who.id)
    return Response(said.wav, media_type="audio/wav", headers={"Cache-Control": "public, max-age=86400"})


def check_daily_limit(db: Session, user: User) -> None:
    """At most N new interviews in any 24 hours, so one account can't tie up the AI."""
    recent = (
        db.query(func.count(Interview.id))
        .filter(Interview.user_id == user.id, Interview.created_at >= utcnow() - timedelta(hours=24))
        .scalar()
    )
    if recent >= settings.max_daily_interviews_per_user:
        raise HTTPException(429, f"That's {settings.max_daily_interviews_per_user} interviews in a day, which is the limit. Come back tomorrow.")


@router.post("/interviews", status_code=201)
def create_interview(body: s.InterviewIn, user: User = Depends(get_current_user), db: Session = Depends(get_db)) -> s.InterviewOut:
    check_daily_limit(db, user)
    seconds = min(body.minutes * 60, settings.max_interview_duration_seconds)
    interview = Interview(
        user_id=user.id, job_role=body.job_role, experience_level=body.experience_level or None,
        interview_type=InterviewType(body.interview_type), difficulty=Difficulty(body.difficulty), duration=seconds,
        interviewer=speech.interviewer(body.interviewer).id,
        job_description=body.job_description or None, resume_text=body.resume_text or None,
        topics_remaining=make_plan(body.job_role, body.interview_type, seconds), topics_completed=[],
    )
    db.add(interview)
    db.commit()
    return interview_out(db, interview)


@router.get("/interviews/{interview_id}")
def get_interview(interview_id: str, user: User = Depends(get_current_user), db: Session = Depends(get_db)) -> s.InterviewOut:
    return interview_out(db, owned_interview(db, user, interview_id))


@router.delete("/interviews/{interview_id}")
def delete_interview(interview_id: str, user: User = Depends(get_current_user), db: Session = Depends(get_db)) -> s.Ok:
    interview = owned_interview(db, user, interview_id)
    db.query(InterviewEvaluation).filter(InterviewEvaluation.interview_id == interview.id).delete()
    practice.forget_interview(db, interview.id)
    db.delete(interview)            # its messages go with it
    db.commit()
    return s.Ok()


@router.get("/interviews/{interview_id}/report")
def report(interview_id: str, user: User = Depends(get_current_user), db: Session = Depends(get_db)) -> s.Report:
    interview = owned_interview(db, user, interview_id)
    ev = evaluation_of(db, interview.id)
    m = dict(ev.speaking_metrics or {}) if ev else {}
    fillers = [s.Filler(word=w, count=n) for w, n in sorted((m.get("filler_breakdown") or {}).items(), key=lambda x: -x[1])]
    known = {k: v for k, v in m.items() if k in s.Speaking.model_fields and v is not None}
    return s.Report(
        interview=interview_out(db, interview), status=ev.status if ev else "NONE",
        # Details of a failure are for the log; people get something they can act on.
        error="The report couldn't be written. Check that Ollama is running, then try again." if ev and ev.status == "FAILED" else None,
        score=ev.overall_score if ev else None, summary=ev.summary if ev else None,
        skills=skills_out(ev.category_scores) if ev and ev.status == "COMPLETED" else [],
        strengths=(ev.strengths or []) if ev else [], weaknesses=(ev.weaknesses or []) if ev else [],
        tips=(ev.improvement_tips or []) if ev else [],
        questions=[s.QuestionFeedback(**q) for q in (ev.question_feedback or [])] if ev else [],
        speaking=s.Speaking(**known, fillers=fillers),
    )


@router.get("/interviews/{interview_id}/report/status")
def report_status(interview_id: str, user: User = Depends(get_current_user), db: Session = Depends(get_db)) -> s.ReportStatus:
    ev = evaluation_of(db, owned_interview(db, user, interview_id).id)
    return s.ReportStatus(status=ev.status if ev else "NONE", score=ev.overall_score if ev else None)


@router.post("/interviews/{interview_id}/report", status_code=202, dependencies=[Depends(ai_call)])
def rewrite_report(
    interview_id: str, background: BackgroundTasks, user: User = Depends(get_current_user), db: Session = Depends(get_db),
) -> s.ReportStatus:
    interview = owned_interview(db, user, interview_id)
    if interview.status not in ENDED:
        raise HTTPException(400, "This interview hasn't finished yet.")
    reset_for_retry(db, interview)
    background.add_task(run_evaluation, interview.id)
    return s.ReportStatus(status="PENDING", score=None)


@router.get("/interviews/{interview_id}/transcript", response_class=Response)
def transcript(
    interview_id: str, format: str = Query("md", pattern="^(md|txt)$"),
    user: User = Depends(get_current_user), db: Session = Depends(get_db),
) -> Response:
    i = owned_interview(db, user, interview_id)
    stamp = i.started_at or i.created_at
    meta = {
        "role": i.job_role, "type": i.interview_type.value.title(), "difficulty": i.difficulty.value.title(),
        "planned_minutes": i.duration // 60, "date": stamp.strftime("%d %b %Y"),
        "status": STATUS_LABELS.get(i.status.value, i.status.value),
    }
    pairs = [(m.speaker.value, m.content) for m in messages_of(db, i.id)]
    name = f"interview-{slugify(i.job_role)}-{stamp:%Y-%m-%d}.{format}"
    return Response(
        to_markdown(meta, pairs) if format == "md" else to_text(meta, pairs),
        media_type="text/markdown" if format == "md" else "text/plain",
        headers={"Content-Disposition": f'attachment; filename="{name}"'},
    )
