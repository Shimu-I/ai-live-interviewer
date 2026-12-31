"""Makes a demo account with a month of interviews, for screenshots and for trying the
dashboard. Uses the database in DATABASE_URL, so point that at a throwaway file:

    DATABASE_URL=sqlite:///demo.db python scripts/demo_data.py
"""
import os
import sys
from datetime import timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
if "DATABASE_URL" not in os.environ:
    sys.exit("Set DATABASE_URL to a throwaway database first, so your own data stays as it is.")

from app.clock import utcnow  # noqa: E402
from app.database import SessionLocal  # noqa: E402
from app.migrate import upgrade_database  # noqa: E402
from app.models import Interview, InterviewEvaluation, InterviewMessage, PracticeQuestion, User  # noqa: E402
from app.models.interview import InterviewStatus  # noqa: E402
from app.models.interview_message import Speaker  # noqa: E402
from app.security import hash_password  # noqa: E402
from app.services.practice import add_attempt, save_weak_answers  # noqa: E402

EMAIL, PASSWORD = "demo@example.com", "demo-password"
TALK = [
    ("AI", "Hi Nadia, I'm Maya. Nice to meet you. To start, could you tell me about a project you're proud of?"),
    ("USER", "Sure. I built a model that predicts which customers are about to leave, for a telecom company. It went from a notebook to something the support team opens every morning."),
    ("AI", "Oh nice, so people really use it. How did you know the model was good enough to hand over?"),
    ("USER", "We mostly looked at recall, because missing a customer costs much more than one extra call. It reached about eighty percent on the last three months."),
    ("AI", "Got it. And what did that recall cost you in false alarms?"),
    ("USER", "Um, precision dropped to around forty percent. We talked to the support lead and they were fine with it, since a call takes two minutes."),
    ("AI", "Makes sense. Say the numbers slowly get worse after launch. How would you notice?"),
    ("USER", "I would watch the input data, like, compare the distributions every week. And I'd keep a small group we don't call, to measure the real effect."),
    ("AI", "I like that last part. That's all from me, Nadia. Thanks for talking with me today."),
]
QUESTIONS = [
    {"question": "How did you know the model was good enough to hand over?", "answer_summary": "Chose recall because missed customers cost more, and reached about 80% on recent data.", "score": 82, "feedback": "You tied the metric to the business cost, which is what the question was after. Naming the test period made it believable."},
    {"question": "What did that recall cost you in false alarms?", "answer_summary": "Precision fell to around 40%, agreed with the support lead.", "score": 74, "feedback": "Honest and concrete. You could go one step further and compare the cost of the extra calls with the customers saved."},
    {"question": "How would you notice the model getting worse?", "answer_summary": "Weekly checks on the input data and a control group.", "score": 61, "feedback": "The control group is a strong idea. You didn't say what change would make you act, or who would be told."},
]
WEAK = ["Gave few specific numbers to back up the result", "Didn't explain the steps taken when the model got worse", "Some answers jumped between ideas without a clear order"]
STRONG = ["Connects technical choices to what they cost the business", "Clear and calm way of explaining", "Honest about trade-offs"]
TIPS = ["End each story with one number that shows the result.", "When you're asked how you'd handle something, name the signal, the limit and the action.", "Say how many points you're going to make before you make them."]
WEAK_QUESTIONS = {
    0: [QUESTIONS[2]],
    8: [{"question": "Tell me about something you built that made a team's week easier.", "answer_summary": "Mentioned data checks, without a result.", "feedback": "The idea is good but there was no outcome.", "score": 38}],
    19: [{"question": "How do you decide between a simple model and a complex one?", "answer_summary": "Said it depends on the data.", "feedback": "Name what it depends on, and give one case where the simple model won.", "score": 47}],
}
# days ago, role, length in seconds, how it ended, score, five skill scores
PAST = [
    (31, "Data Scientist", 290, "TIME_EXPIRED", 48, (55, 50, 47, 45, 38)), (26, "Data Scientist", 580, "COMPLETED", 55, (62, 54, 53, 52, 45)),
    (19, "Machine Learning Engineer", 610, "COMPLETED", 58, (64, 58, 60, 55, 47)), (12, "Machine Learning Engineer", 190, "QUIT", 52, (60, 55, 54, 50, 41)),
    (8, "Data Scientist", 900, "COMPLETED", 66, (72, 66, 67, 63, 55)), (5, "MLOps Engineer", 640, "COMPLETED", 63, (71, 59, 66, 64, 54)),
    (2, "Data Scientist", 870, "COMPLETED", 71, (78, 72, 71, 69, 60)), (1, "Machine Learning Engineer", 760, "COMPLETED", 69, (76, 68, 72, 67, 62)),
    (0, "Data Scientist", 842, "COMPLETED", 76, (82, 77, 76, 74, 68)),
]
KEYS = ("communication", "role_knowledge", "problem_solving", "structure_clarity", "examples_evidence")


def main():
    from app.services.metrics import compute_speaking_metrics

    upgrade_database()
    with SessionLocal() as db:
        if db.query(User).filter(User.email == EMAIL).first():
            sys.exit("The demo account is already there.")
        user = User(email=EMAIL, hashed_password=hash_password(PASSWORD), full_name="Nadia")
        db.add(user)
        db.flush()
        for days, role, seconds, status, score, skills in PAST:
            start = utcnow() - timedelta(days=days, minutes=40)
            interview = Interview(user_id=user.id, job_role=role, experience_level="Junior", duration=900, status=InterviewStatus(status),
                                  created_at=start, started_at=start, ended_at=start + timedelta(seconds=seconds), actual_duration=seconds, interviewer="maya")
            db.add(interview)
            db.flush()
            for i, (who, text) in enumerate(TALK, 1):
                db.add(InterviewMessage(interview_id=interview.id, speaker=Speaker(who), content=text, sequence_number=i))
            db.add(InterviewEvaluation(
                interview_id=interview.id, user_id=user.id, status="COMPLETED", overall_score=score, category_scores=dict(zip(KEYS, skills)),
                summary="You explained your work clearly and linked your choices to what they meant for the business. The strongest moment was the trade-off between recall and false alarms. Answers about what happens after launch stayed general.",
                strengths=STRONG[days % 3:], weaknesses=WEAK[days % 2:], improvement_tips=TIPS, question_feedback=QUESTIONS,
                speaking_metrics=compute_speaking_metrics([t for w, t in TALK if w == "USER"]), created_at=start,
            ))
            db.flush()
            if days in (0, 8, 19):        # what the report writer would have saved
                save_weak_answers(db, interview, WEAK_QUESTIONS[days])
        db.flush()
        tried = db.query(PracticeQuestion).filter(PracticeQuestion.user_id == user.id, PracticeQuestion.score == 38).one()
        for score, good, missing in ((58, "You named a real project.", "The result is missing."), (79, "You gave the size of the change and how you measured it.", "Say what you would do next.")):
            add_attempt(db, tried, "I moved the training data checks to the start of the pipeline, and the weekly failures went from four to one.",
                        {"score": score, "good": good, "missing": missing, "stronger": "I moved the data checks to the start of the pipeline, so bad files stopped before training. Weekly failures went from four to one. Next I would alert the team that sends the files."})
        db.commit()
    print(f"Made {EMAIL} (password: {PASSWORD})")


if __name__ == "__main__":
    main()
