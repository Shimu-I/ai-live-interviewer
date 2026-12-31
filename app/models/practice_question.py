import enum
import uuid

from sqlalchemy import Column, String, DateTime, ForeignKey, Enum, Integer, Text
from sqlalchemy.orm import relationship

from app.clock import utcnow
from app.database import Base


def gen_id() -> str:
    return str(uuid.uuid4())


class PracticeStatus(str, enum.Enum):
    NEW = "NEW"
    PRACTICING = "PRACTICING"
    COMPLETED = "COMPLETED"
    ARCHIVED = "ARCHIVED"


class PracticeCategory(str, enum.Enum):
    UNANSWERED = "UNANSWERED"
    WEAK_ANSWER = "WEAK_ANSWER"
    TECHNICAL = "TECHNICAL"
    BEHAVIORAL = "BEHAVIORAL"
    PROBLEM_SOLVING = "PROBLEM_SOLVING"
    BOOKMARKED = "BOOKMARKED"


class PracticeQuestion(Base):
    __tablename__ = "practice_questions"

    id = Column(String, primary_key=True, default=gen_id)
    user_id = Column(String, ForeignKey("users.id"), nullable=False, index=True)
    interview_id = Column(String, ForeignKey("interviews.id"), nullable=True)
    message_id = Column(String, ForeignKey("interview_messages.id"), nullable=True)

    question = Column(Text, nullable=False)
    previous_answer = Column(Text, nullable=True)
    job_role = Column(String, nullable=True)
    score = Column(Integer, nullable=True)      # what the first answer got, in the interview
    feedback = Column(Text, nullable=True)      # and what was said about it
    category = Column(Enum(PracticeCategory), default=PracticeCategory.WEAK_ANSWER)
    status = Column(Enum(PracticeStatus), default=PracticeStatus.NEW)

    created_at = Column(DateTime, default=utcnow)

    attempts = relationship("PracticeAttempt", cascade="all, delete-orphan", order_by="PracticeAttempt.created_at")
    bookmark = relationship("QuestionBookmark", cascade="all, delete-orphan", uselist=False)


class PracticeAttempt(Base):
    """One more try at a question, with what the coach said about it."""
    __tablename__ = "practice_attempts"

    id = Column(String, primary_key=True, default=gen_id)
    question_id = Column(String, ForeignKey("practice_questions.id"), nullable=False, index=True)

    answer = Column(Text, nullable=False)
    score = Column(Integer, nullable=False)
    good = Column(Text, nullable=False)
    missing = Column(Text, nullable=False)
    stronger = Column(Text, nullable=False)
    created_at = Column(DateTime, default=utcnow)
