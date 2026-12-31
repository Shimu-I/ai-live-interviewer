"""
API smoke test: runs the REAL FastAPI app (all routers, templates, database) in-process with a
temporary SQLite file. No Ollama, Whisper or Piper needed: the AI report writer is replaced by a
canned reply. It signs up two users, runs an interview, writes the report, and checks that one
user cannot see another user's data.

Run it with the virtual environment active (needs fastapi etc. from requirements.txt):
    python -m unittest discover -s tests/api -t . -p "check_*.py" -v
"""
import json
import os
import re
import tempfile
import unittest
import uuid
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[2]
os.chdir(ROOT)  # templates and static files are loaded relative to the project root
_TMP = tempfile.mkdtemp(prefix="ali-smoke-")
os.environ["DATABASE_URL"] = f"sqlite:///{_TMP}/smoke.db"
os.environ["JWT_SECRET"] = "smoke-test-secret-that-is-long-enough-for-hs256"

from fastapi.testclient import TestClient  # noqa: E402  (imported after the environment is set)
from app.main import app  # noqa: E402

PASSWORD = "secret123"
REPORT = json.dumps({
    "overall_score": 64,
    "category_scores": {"communication": 70, "role_knowledge": 55, "problem_solving": 60,
                        "structure_clarity": 65, "examples_evidence": 50},
    "summary": "A decent first interview.",
    "strengths": ["Clear explanations"],
    "weaknesses": ["Thin examples"],
    "improvement_tips": ["Use the STAR structure"],
    "question_feedback": [],
})


def new_client():
    return TestClient(app, follow_redirects=False)


def sign_up(client, email, name):
    r = client.post("/signup", data={"email": email, "password": PASSWORD, "full_name": name})
    assert r.status_code == 303 and r.headers["location"] == "/dashboard", (r.status_code, r.text[:300])


class UserJourney(unittest.TestCase):
    """Tests run in order (test_01, test_02, ...) and share state on the class."""

    @classmethod
    def setUpClass(cls):
        cls.alice_email = f"alice-{uuid.uuid4().hex[:8]}@test.io"
        cls.alice = new_client()
        sign_up(cls.alice, cls.alice_email, "Alice")

    def test_01_pages_for_a_new_user(self):
        self.assertIn("AI Live Interviewer", new_client().get("/").text)
        dash = self.alice.get("/dashboard")
        self.assertEqual(dash.status_code, 200)
        self.assertIn("Welcome back, Alice", dash.text)
        self.assertIn("No interviews yet", dash.text)
        setup = self.alice.get("/setup")
        self.assertEqual(setup.status_code, 200)
        self.assertIn("Set up your interview", setup.text)

    def test_02_create_interview_and_open_pages(self):
        r = self.alice.post("/interviews", data={
            "job_role": "RAG Engineer", "experience_level": "Junior", "interview_type": "MIXED",
            "difficulty": "ADAPTIVE", "duration_minutes": "5", "custom_duration_minutes": "",
            "job_description": "", "resume_text": "",
        })
        self.assertEqual(r.status_code, 303, r.text[:300])
        match = re.match(r"^/interviews/([0-9a-f-]{36})/ready$", r.headers["location"])
        self.assertTrue(match, r.headers["location"])
        UserJourney.iid = match.group(1)

        self.assertIn("Begin interview", self.alice.get(f"/interviews/{self.iid}/ready").text)
        live = self.alice.get(f"/interviews/{self.iid}/live")
        self.assertEqual(live.status_code, 200)
        self.assertIn("WRAP_UP_SECONDS = 45", live.text)      # 5 minutes -> 45 s wrap-up window
        self.assertIn("isn't finished", self.alice.get(f"/interviews/{self.iid}/report").text)

    def test_03_finish_interview_and_read_report(self):
        iid = self.iid
        msg = self.alice.post(f"/api/interviews/{iid}/messages",
                              json={"speaker": "USER", "content": "I built a RAG pipeline with chunking and reranking."})
        self.assertEqual(msg.status_code, 200, msg.text)

        with mock.patch("app.services.evaluation._call_ollama", return_value=REPORT):
            end = self.alice.post(f"/api/interviews/{iid}/end", json={"status": "QUIT", "actual_duration": 42})
        self.assertEqual(end.status_code, 200, end.text)

        status = self.alice.get(f"/api/interviews/{iid}/evaluation-status").json()
        self.assertEqual(status["status"], "COMPLETED", status)
        self.assertEqual(status["overall_score"], 64)

        again = self.alice.post(f"/api/interviews/{iid}/end", json={"status": "COMPLETED", "actual_duration": 99})
        self.assertTrue(again.json().get("already_ended"))

        report = self.alice.get(f"/interviews/{iid}/report")
        self.assertEqual(report.status_code, 200)
        self.assertIn("Interviewer's verdict", report.text)
        self.assertIn("A decent first interview.", report.text)

    def test_04_dashboard_and_downloads(self):
        dash = self.alice.get("/dashboard")
        self.assertIn("RAG Engineer", dash.text)
        self.assertIn("View report", dash.text)
        for section in ("Skill radar", "Your focus plan", "Your strengths", "What keeps coming up", "Concrete examples", "<svg"):
            self.assertIn(section, dash.text, section)
        self.assertNotIn("Where you're lacking", dash.text)
        self.assertIn("RAG Engineer", self.alice.get("/dashboard?status=quit").text)
        self.assertIn("No interviews match", self.alice.get("/dashboard?status=completed").text)

        md = self.alice.get(f"/interviews/{self.iid}/download?format=md")
        self.assertEqual(md.status_code, 200)
        self.assertIn("attachment", md.headers["content-disposition"])
        self.assertIn("### Candidate", md.text)
        self.assertIn("chunking and reranking", md.text)
        txt = self.alice.get(f"/interviews/{self.iid}/download?format=txt")
        self.assertIn("CANDIDATE:", txt.text)

    def test_05_other_users_cannot_see_it(self):
        bob = new_client()
        sign_up(bob, f"bob-{uuid.uuid4().hex[:8]}@test.io", "Bob")
        iid = self.iid
        for url in (f"/interviews/{iid}/report", f"/interviews/{iid}/download?format=md",
                    f"/api/interviews/{iid}/evaluation-status", f"/interviews/{iid}/live"):
            self.assertEqual(bob.get(url).status_code, 404, url)
        self.assertEqual(bob.post(f"/api/interviews/{iid}/messages",
                                  json={"speaker": "USER", "content": "hi"}).status_code, 404)
        self.assertIn("No interviews yet", bob.get("/dashboard").text)

    def test_06_login_and_protected_pages(self):
        ok = new_client().post("/login", data={"email": self.alice_email, "password": PASSWORD})
        self.assertEqual((ok.status_code, ok.headers["location"]), (303, "/dashboard"))
        bad = new_client().post("/login", data={"email": self.alice_email, "password": "wrong-password"})
        self.assertEqual(bad.status_code, 400)

        anonymous = new_client()
        self.assertEqual(anonymous.get("/dashboard").status_code, 401)
        browser = anonymous.get("/dashboard", headers={"accept": "text/html"})
        self.assertEqual((browser.status_code, browser.headers["location"]), (303, "/login"))

    def test_07_wildcard_host_redirects_to_localhost(self):
        r = new_client().get("/", headers={"host": "0.0.0.0:8000"})
        self.assertEqual(r.status_code, 307)
        self.assertTrue(r.headers["location"].startswith("http://localhost:8000"), r.headers["location"])


if __name__ == "__main__":
    unittest.main()
