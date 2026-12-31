"""Shapes of everything the API takes and returns. The front end's TypeScript types are
generated from these, so a change here that breaks the front end fails the build."""
from datetime import datetime
from typing import Annotated, Literal

from pydantic import BaseModel, EmailStr, Field, StringConstraints

Text = Annotated[str, StringConstraints(strip_whitespace=True)]
Status = Literal["CREATED", "STARTING", "ACTIVE", "PAUSED", "COMPLETED", "QUIT", "TIME_EXPIRED", "FAILED"]
Kind = Literal["TECHNICAL", "HR", "BEHAVIORAL", "MIXED", "CUSTOM"]
Level = Literal["EASY", "MEDIUM", "HARD", "ADAPTIVE"]
EvalStatus = Literal["NONE", "PENDING", "COMPLETED", "SKIPPED", "FAILED"]


class Ok(BaseModel):
    ok: bool = True


# ── accounts ─────────────────────────────────────────────────────────────
class Signup(BaseModel):
    email: EmailStr
    password: str = Field(min_length=8, max_length=200)
    full_name: Annotated[str, StringConstraints(strip_whitespace=True, max_length=80)] = ""


class Login(BaseModel):
    email: EmailStr
    password: str = Field(max_length=200)


class Me(BaseModel):
    id: str
    email: str
    full_name: str | None


# ── setting up ───────────────────────────────────────────────────────────
class RoleOut(BaseModel):
    id: str
    title: str
    group: str
    blurb: str


class Source(BaseModel):
    name: str
    url: str


class PrepQuestion(BaseModel):
    short: str
    question: str
    points: list[str]
    source: Source


class Guide(BaseModel):
    """What to prepare for one role."""
    id: str
    title: str
    group: str
    blurb: str
    questions: list[PrepQuestion]
    behavioral: list[PrepQuestion]
    hr: list[PrepQuestion]


class InterviewerOut(BaseModel):
    id: str
    name: str
    style: str


class Options(BaseModel):
    roles: list[RoleOut]
    levels: list[str]
    durations: list[int]
    max_minutes: int
    interviewers: list[InterviewerOut]


class Check(BaseModel):
    ok: bool
    detail: str


class Health(BaseModel):
    """Whether each part of the AI is ready, with what to do when it isn't."""
    ready: bool
    model: Check
    hearing: Check
    voice: Check


class Topic(BaseModel):
    """Something to ask about, with the line it comes from."""
    source: Literal["job", "resume"]
    topic: Annotated[str, StringConstraints(strip_whitespace=True, min_length=2, max_length=100)]
    quote: Annotated[str, StringConstraints(strip_whitespace=True, max_length=300)]


class TopicsIn(BaseModel):
    source: Literal["job", "resume"]
    text: Annotated[str, StringConstraints(strip_whitespace=True, min_length=20, max_length=20000)]
    job_role: Annotated[str, StringConstraints(strip_whitespace=True, max_length=80)] = ""


class DocumentText(BaseModel):
    text: str


class InterviewIn(BaseModel):
    job_role: Annotated[str, StringConstraints(strip_whitespace=True, min_length=2, max_length=80)]
    experience_level: Annotated[str, StringConstraints(strip_whitespace=True, max_length=40)] | None = None
    interview_type: Kind = "MIXED"
    difficulty: Level = "ADAPTIVE"
    minutes: int = Field(10, ge=1, le=120)
    interviewer: str | None = None
    job_description: Annotated[str, StringConstraints(strip_whitespace=True, max_length=12000)] = ""
    resume_text: Annotated[str, StringConstraints(strip_whitespace=True, max_length=20000)] = ""
    focus: list[Topic] = Field([], max_length=7)


class Message(BaseModel):
    id: str
    speaker: Literal["AI", "USER"]
    text: str


class InterviewOut(BaseModel):
    id: str
    job_role: str
    experience_level: str | None
    interview_type: Kind
    difficulty: Level
    seconds: int
    status: Status
    interviewer: InterviewerOut
    created_at: datetime
    started_at: datetime | None
    actual_seconds: int | None
    topics: list[str]
    messages: list[Message]


# ── report ───────────────────────────────────────────────────────────────
class Skill(BaseModel):
    key: str
    label: str
    score: int
    latest: int | None = None


class Found(BaseModel):
    """What was in an answer: the facts its score comes from."""
    answered: Literal["no", "partly", "yes"]
    detail: Literal["none", "some", "specific"]
    reason: bool
    result: Literal["none", "vague", "measured"]


class StrategyStep(BaseModel):
    title: str
    hint: str
    shows: Literal["answered", "detail", "reason", "result"]     # the fact in `Found` this step provides
    cues: list[str]


class Strategy(BaseModel):
    """How to approach a question. Not an answer."""
    kind: Literal["story", "approach", "choice", "concept", "you"]
    name: str
    looks_for: str
    steps: list[StrategyStep]
    avoid: str


class QuestionFeedback(BaseModel):
    question: str
    answer_summary: str
    feedback: str
    score: int | None
    found: Found | None = None              # missing in reports from before it was kept
    strategy: Strategy


class Filler(BaseModel):
    word: str
    count: int


class Speaking(BaseModel):
    answers_given: int = 0
    skipped_answers: int = 0
    total_words: int = 0
    avg_words_per_answer: float = 0
    very_short_answers: int = 0
    fillers_per_100_words: float = 0
    fillers: list[Filler] = []


class Report(BaseModel):
    interview: InterviewOut
    status: EvalStatus
    error: str | None
    score: int | None
    summary: str | None
    skills: list[Skill]
    strengths: list[str]
    weaknesses: list[str]
    tips: list[str]
    questions: list[QuestionFeedback]
    adding_cues: bool                       # the strategies are still getting their cues
    speaking: Speaking


class ReportStatus(BaseModel):
    status: EvalStatus
    score: int | None


# ── dashboard ────────────────────────────────────────────────────────────
class Day(BaseModel):
    label: str
    weekday: str
    count: int
    minutes: float


class ScorePoint(BaseModel):
    id: str
    score: int
    role: str
    date: str


class RoleRow(BaseModel):
    role: str
    count: int
    minutes: float
    avg_score: int | None


class Theme(BaseModel):
    key: str
    label: str
    interviews: int
    total: int
    headline: str
    tip: str
    issues: list[str]


class Focus(BaseModel):
    key: str
    label: str
    avg: int
    goal: int
    action: str


class Strength(BaseModel):
    label: str
    count: int


class HistoryRow(BaseModel):
    id: str
    role: str
    type: str
    status: Status
    status_label: str
    date_label: str
    time_label: str
    duration_label: str
    score: int | None
    eval_status: EvalStatus


class Dashboard(BaseModel):
    has_data: bool
    given: int
    completed: int
    minutes_total: float
    average: int | None
    best: int | None
    latest: int | None
    trend: float | None
    streak: int
    week_interviews: int
    days: list[Day]
    scores: list[ScorePoint]
    skills: list[Skill]
    focus: list[Focus]
    strengths: list[Strength]
    themes: list[Theme]
    roles: list[RoleRow]
    history: list[HistoryRow]


# ── practice ─────────────────────────────────────────────────────────────
class PracticeIn(BaseModel):
    """A question from one of your reports, or one you typed yourself."""
    question: Annotated[str, StringConstraints(strip_whitespace=True, min_length=8, max_length=400)]
    interview_id: str | None = None
    job_role: Annotated[str, StringConstraints(strip_whitespace=True, max_length=80)] = ""


class AnswerIn(BaseModel):
    answer: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=6000)]


class BookmarkIn(BaseModel):
    on: bool


class Attempt(BaseModel):
    id: str
    answer: str
    score: int
    good: str
    missing: str
    stronger: str
    created_at: datetime


class PracticeQuestionOut(BaseModel):
    id: str
    question: str
    job_role: str | None
    status: Literal["NEW", "PRACTICING", "COMPLETED", "ARCHIVED"]
    bookmarked: bool
    score: int | None
    feedback: str | None
    previous_answer: str | None
    strategy: Strategy
    interview_id: str | None
    attempts: list[Attempt]
    created_at: datetime


class Heard(BaseModel):
    text: str
