"""Practice: weak answers are saved by themselves, can be tried again, and stay private."""
import json
import unittest
import uuid
from unittest import mock

from tests.api.support import REPORT, V1, new_client, sign_up  # sets the test database first

from app.database import SessionLocal
from app.models import Interview, PracticeAttempt, PracticeQuestion
from app.models.interview import InterviewStatus
from app.models.interview_message import Speaker
from app.services.evaluation import run_evaluation
from app.services.lifecycle import add_message, finish_interview
from app.services.practice import _same, read_feedback

FEEDBACK = [
    {"question": "How did you test it?", "answer_summary": "By hand.", "feedback": "Too vague.", "score": 45},
    {"question": "What would you do differently?", "answer_summary": "No answer.", "feedback": "Not answered.", "score": 10},
    {"question": "Why this role and why now?", "answer_summary": "Clear reasons.", "feedback": "Good.", "score": 85},
]
WITH_QUESTIONS = json.dumps({**json.loads(REPORT), "question_feedback": FEEDBACK})
LONG = "I split the data by month, trained on the first ten and checked the last two."


def coach(score):
    return json.dumps({"good": "Concrete.", "missing": "The result.", "stronger": "I trained on ten months.", "score": score})


def model(reply):
    return mock.patch("app.services.evaluation._call_ollama", return_value=reply)


class Feedback(unittest.TestCase):
    def test_reads_a_good_reply(self):
        raw = json.dumps({"good": "Clear  start.", "missing": "No result.", "stronger": "I cut it by [your number].", "score": "72"})
        self.assertEqual(read_feedback(raw), {"score": 72, "good": "Clear start.", "missing": "No result.", "stronger": "I cut it by [your number]."})

    def test_refuses_an_unusable_reply(self):
        for raw in ("sorry", "{}", json.dumps({"score": 50}), json.dumps({"good": "x", "missing": "y"})):
            with self.assertRaises(ValueError, msg=raw):
                read_feedback(raw)

    def test_same_question_despite_punctuation(self):
        self.assertEqual(_same("How did you test it?"), _same("how did you  test it"))


class Practice(unittest.TestCase):
    def setUp(self):
        self.client = new_client()
        sign_up(self.client, f"p-{uuid.uuid4().hex[:8]}@test.io", "Practice")
        self.iid = self.client.post(f"{V1}/interviews", json={"job_role": "Data Scientist", "minutes": 5}).json()["id"]
        with SessionLocal() as db:
            add_message(db, self.iid, Speaker.USER, "I tested it by hand, mostly, on a few examples.")
            finish_interview(db, db.get(Interview, self.iid), InterviewStatus.COMPLETED, 200)
        self.write_report()

    def write_report(self):
        with model(WITH_QUESTIONS):
            run_evaluation(self.iid)

    def saved(self):
        return {q["question"]: q for q in self.client.get(f"{V1}/practice").json()}

    def test_only_weak_answers_are_saved_and_never_twice(self):
        self.assertEqual(set(self.saved()), {"How did you test it?", "What would you do differently?"})
        self.write_report()
        self.assertEqual(len(self.saved()), 2)
        q = self.saved()["How did you test it?"]
        self.assertEqual((q["score"], q["previous_answer"], q["job_role"], q["status"]), (45, "By hand.", "Data Scientist", "NEW"))

    def test_trying_again_until_it_is_good(self):
        qid = self.saved()["How did you test it?"]["id"]
        for score, status in ((60, "PRACTICING"), (82, "COMPLETED"), (50, "COMPLETED")):
            with model(coach(score)):
                r = self.client.post(f"{V1}/practice/{qid}/attempts", json={"answer": LONG})
            self.assertEqual((r.status_code, r.json()["score"]), (201, score))
            self.assertEqual(self.saved()["How did you test it?"]["status"], status)
        self.assertEqual([a["score"] for a in self.saved()["How did you test it?"]["attempts"]], [60, 82, 50])
        with model(coach(95)):
            r = self.client.post(f"{V1}/practice/{qid}/attempts", json={"answer": "I just did."})
        self.assertLessEqual(r.json()["score"], 35, "three words are not a strong answer")

    def test_trouble_with_the_model_is_explained_and_saves_nothing(self):
        qid = self.saved()["How did you test it?"]["id"]
        for bad in (model("no json"), mock.patch("app.services.evaluation._call_ollama", side_effect=RuntimeError("secret path"))):
            with bad:
                r = self.client.post(f"{V1}/practice/{qid}/attempts", json={"answer": LONG})
            self.assertEqual(r.status_code, 503)
            self.assertNotIn("secret", r.text)
        self.assertEqual(self.saved()["How did you test it?"]["attempts"], [])

    def test_bookmarks_and_own_questions(self):
        own = self.client.post(f"{V1}/practice", json={"question": "Why this role and why now?", "interview_id": self.iid}).json()
        again = self.client.post(f"{V1}/practice", json={"question": "why this role, and why now"}).json()
        self.assertEqual((own["id"], own["bookmarked"], own["job_role"]), (again["id"], True, "Data Scientist"))
        off = self.client.post(f"{V1}/practice/{own['id']}/bookmark", json={"on": False}).json()
        self.assertFalse(off["bookmarked"])
        self.assertEqual(self.client.delete(f"{V1}/practice/{own['id']}").status_code, 200)
        self.assertNotIn(own["question"], self.saved())

    def test_deleting_the_interview_keeps_only_what_was_worked_on(self):
        qid = self.saved()["How did you test it?"]["id"]
        with model(coach(60)):
            self.client.post(f"{V1}/practice/{qid}/attempts", json={"answer": LONG})
        self.client.delete(f"{V1}/interviews/{self.iid}")
        left = self.saved()
        self.assertEqual(set(left), {"How did you test it?"})
        self.assertEqual((left["How did you test it?"]["previous_answer"], left["How did you test it?"]["interview_id"]), (None, None))
        self.client.delete(f"{V1}/practice/{qid}")
        with SessionLocal() as db:
            self.assertEqual(db.query(PracticeAttempt).filter(PracticeAttempt.question_id == qid).count(), 0)

    def test_other_people_see_nothing(self):
        qid = self.saved()["How did you test it?"]["id"]
        other = new_client()
        self.assertEqual(other.get(f"{V1}/practice").status_code, 401)
        sign_up(other, f"o-{uuid.uuid4().hex[:8]}@test.io", "Other")
        self.assertEqual(other.get(f"{V1}/practice").json(), [])
        self.assertEqual(other.post(f"{V1}/practice/{qid}/attempts", json={"answer": LONG}).status_code, 404)
        self.assertEqual(other.post(f"{V1}/practice/{qid}/bookmark", json={"on": True}).status_code, 404)
        self.assertEqual(other.delete(f"{V1}/practice/{qid}").status_code, 404)
        self.assertEqual(other.get(f"{V1}/practice/{qid}/audio").status_code, 404)
        self.assertEqual(other.post(f"{V1}/practice", json={"question": "How did you test it?", "interview_id": self.iid}).status_code, 404)

    def test_spoken_answers_become_text(self):
        with mock.patch("app.services.stt.transcribe_samples", return_value="I split it by month."):
            r = self.client.post(f"{V1}/practice/transcribe", content=bytes(3200), headers={"content-type": "application/octet-stream"})
            self.assertEqual(r.json(), {"text": "I split it by month."})
            r = self.client.post(f"{V1}/practice/transcribe", content=bytes(32000 * 181), headers={"content-type": "application/octet-stream"})
            self.assertEqual(r.status_code, 413)


if __name__ == "__main__":
    unittest.main()
