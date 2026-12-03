import uuid
from datetime import datetime

from sqlalchemy import Column, String, Integer, DateTime, ForeignKey, JSON, Text

from app.database import Base


def gen_id() -> str:
    return str(uuid.uuid4())


class InterviewEvaluation(Base):
    """
    The AI interviewer's written judgement of one finished interview: scores,
    strengths, weaknesses, tips, per-question feedback and speaking metrics.
    One row per interview. Powers the report page and the dashboard analytics.
    """
    __tablename__ = "interview_evaluations"

    id = Column(String, primary_key=True, default=gen_id)
    interview_id = Column(String, ForeignKey("interviews.id"), unique=True, nullable=False, index=True)
    user_id = Column(String, ForeignKey("users.id"), nullable=False, index=True)

    # PENDING (being written) | COMPLETED | SKIPPED (nothing to judge) | FAILED
    status = Column(String, default="PENDING", nullable=False)

    overall_score = Column(Integer, nullable=True)
    category_scores = Column(JSON, default=dict)
    summary = Column(Text, nullable=True)
    strengths = Column(JSON, default=list)
    weaknesses = Column(JSON, default=list)
    improvement_tips = Column(JSON, default=list)
    question_feedback = Column(JSON, default=list)
    speaking_metrics = Column(JSON, default=dict)

    model_used = Column(String, nullable=True)
    error = Column(Text, nullable=True)

    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
