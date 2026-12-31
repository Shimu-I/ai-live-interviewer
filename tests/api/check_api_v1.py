"""The typed API: accounts, setting up, reports, dashboard, and that nobody sees another
person's data."""
import json
import unittest
import uuid
from unittest import mock

from tests.api.support import REPORT, V1, new_client  # sets the test database first

from app.database import SessionLocal
from app.main import app
from app.models import Interview, InterviewEvaluation, InterviewMessage
from app.models.interview import InterviewStatus
from app.models.interview_message import Speaker
from app.services.evaluation import run_evaluation
from app.services.lifecycle import add_message, finish_interview



def account(name="Sam"):
    client = new_client()
    email = f"Api-{uuid.uuid4().hex[:8]}@test.io"
    r = client.post(f"{V1}/auth/signup", json={"email": email, "password": "long enough", "full_name": name})
    assert r.status_code == 201, r.text
    return client, email


def finished(client, **extra):
    """An interview with one exchange and a written report."""
    iid = client.post(f"{V1}/interviews", json={"job_role": "RAG Engineer", "minutes": 5, **extra}).json()["id"]
    with SessionLocal() as db:
        add_message(db, iid, Speaker.AI, "How did you split the documents?")
        add_message(db, iid, Speaker.USER, "Um, by headings, with a small overlap between the pieces.")
        finish_interview(db, db.get(Interview, iid), InterviewStatus.COMPLETED, 240)
    with mock.patch("app.services.evaluation._call_ollama", return_value=REPORT):
        run_evaluation(iid)
    return iid


class ApiV1(unittest.TestCase):
    def test_scores_follow_from_what_is_in_the_answers(self):
        client, _ = account()
        iid = client.post(f"{V1}/interviews", json={"job_role": "Data Scientist", "minutes": 10}).json()["id"]
        note = {"number": 1, "answered": "yes", "detail": "specific", "reason": False, "result": "measured"}
        with SessionLocal() as db:
            add_message(db, iid, Speaker.AI, "How did you split the documents?")
            add_message(db, iid, Speaker.USER, "By headings, with an overlap of fifty words, because shorter pieces lost their meaning.")
            finish_interview(db, db.get(Interview, iid), InterviewStatus.COMPLETED, 240)

        def model(messages, form="json", *_):
            return REPORT if form == "json" else json.dumps({"answers": [note]})
        with mock.patch("app.services.evaluation._call_ollama", model):
            run_evaluation(iid)
        self.assertEqual(client.get(f"{V1}/interviews/{iid}/report").json()["score"], 95)

    def test_accounts(self):
        client, email = account()
        me = client.get(f"{V1}/auth/me").json()
        self.assertEqual((me["email"], me["full_name"]), (email.lower(), "Sam"))
        self.assertNotIn("password", str(me))
        again = new_client().post(f"{V1}/auth/signup", json={"email": email.upper(), "password": "long enough"})
        self.assertEqual(again.status_code, 409)
        other = new_client()
        self.assertEqual(other.post(f"{V1}/auth/login", json={"email": email, "password": "wrong"}).status_code, 400)
        self.assertIsNone(other.get(f"{V1}/auth/me").json())
        r = other.post(f"{V1}/auth/login", json={"email": email.upper(), "password": "long enough"})
        self.assertEqual(r.status_code, 200)
        self.assertIn("httponly", r.headers["set-cookie"].lower())
        self.assertIn("samesite=lax", r.headers["set-cookie"].lower())
        other.post(f"{V1}/auth/logout")
        self.assertIsNone(other.get(f"{V1}/auth/me").json())

    def test_bad_input_is_refused(self):
        client, _ = account()
        for body in ({"job_role": ""}, {"job_role": "X" * 200}, {"job_role": "Dev", "minutes": 0}, {"job_role": "Dev", "difficulty": "BRUTAL"}):
            self.assertEqual(client.post(f"{V1}/interviews", json=body).status_code, 422, body)
        self.assertEqual(new_client().post(f"{V1}/auth/signup", json={"email": "x@test.io", "password": "short"}).status_code, 422)

    def test_create_with_a_plan(self):
        client, _ = account()
        options = client.get(f"{V1}/options").json()
        self.assertGreaterEqual(len(options["roles"]), 14)
        r = client.post(f"{V1}/interviews", json={"job_role": "RAG Engineer", "minutes": 10, "interviewer": "george"})
        self.assertEqual(r.status_code, 201, r.text)
        self.assertEqual(r.json()["interviewer"]["name"], "George")
        self.assertEqual(len(r.json()["topics"]), 5)

    def test_questions_to_prepare_are_open_to_everyone(self):
        from app.services.roles import ROLES
        client = new_client()
        for role in ROLES:
            guide = client.get(f"{V1}/roles/{role.id}").json()
            self.assertEqual([len(guide[k]) for k in ("questions", "behavioral", "hr")], [8, 8, 8])
            self.assertTrue(all(q["source"]["url"].startswith("https://") for q in guide["questions"]))
        self.assertEqual(client.get(f"{V1}/roles/astronaut").status_code, 404)

    def test_any_length_up_to_two_hours(self):
        client, _ = account()
        made = client.post(f"{V1}/interviews", json={"job_role": "Data Scientist", "minutes": 37})
        self.assertEqual(made.json()["seconds"], 37 * 60)
        self.assertEqual(client.post(f"{V1}/interviews", json={"job_role": "Data Scientist", "minutes": 0}).status_code, 422)

    def test_report_dashboard_and_transcript(self):
        client, _ = account()
        iid = finished(client)
        report = client.get(f"{V1}/interviews/{iid}/report").json()
        self.assertEqual((report["status"], report["score"], len(report["skills"])), ("COMPLETED", 64, 5))
        self.assertEqual(report["speaking"]["fillers"], [{"word": "um", "count": 1}])
        dash = client.get(f"{V1}/dashboard").json()
        self.assertEqual((dash["given"], dash["average"], dash["history"][0]["id"]), (1, 64, iid))
        self.assertEqual(client.get(f"{V1}/dashboard?status=quit").json()["history"], [])
        md = client.get(f"{V1}/interviews/{iid}/transcript")
        self.assertIn("by headings", md.text)
        self.assertIn("attachment", md.headers["content-disposition"])

    def test_failure_details_stay_in_the_log(self):
        client, _ = account()
        iid = finished(client)
        with SessionLocal() as db:
            ev = db.query(InterviewEvaluation).filter_by(interview_id=iid).one()
            ev.status, ev.error = "FAILED", "RuntimeError: secret path /home/x"
            db.commit()
        report = client.get(f"{V1}/interviews/{iid}/report").json()
        self.assertNotIn("/home/x", report["error"])

    def test_other_people_see_nothing(self):
        owner, _ = account()
        iid = finished(owner)
        for client, code in ((account("Eve")[0], 404), (new_client(), 401)):
            for method, path in (("GET", ""), ("DELETE", ""), ("GET", "/report"), ("GET", "/report/status"), ("POST", "/report"), ("GET", "/transcript")):
                self.assertEqual(client.request(method, f"{V1}/interviews/{iid}{path}").status_code, code, (method, path))

    def test_delete_removes_everything(self):
        client, _ = account()
        iid = finished(client)
        self.assertEqual(client.delete(f"{V1}/interviews/{iid}").status_code, 200)
        with SessionLocal() as db:
            for table in (InterviewMessage, InterviewEvaluation):
                self.assertEqual(db.query(table).filter_by(interview_id=iid).count(), 0)

    def test_every_route_is_typed(self):
        spec = app.openapi()
        for path, methods in spec["paths"].items():
            if path.startswith(V1) and not path.endswith(("/transcript", "/sample", "/audio")):
                for method, op in methods.items():
                    ok = next(v for k, v in op["responses"].items() if k.startswith("2"))
                    self.assertTrue(ok["content"]["application/json"]["schema"], (method, path))


if __name__ == "__main__":
    unittest.main()
