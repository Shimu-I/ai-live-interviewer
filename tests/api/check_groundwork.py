"""Groundwork: migrations keep old data, the login secret is private, unfinished reports are
picked up after a restart, and the daily limit is enforced."""
import sqlite3
import tempfile
import unittest
import uuid
from pathlib import Path
from unittest import mock

from tests.api.support import REPORT, V1, new_client, sign_up  # sets the test database first

from app.config import PUBLIC_SECRETS, load_or_create_secret, settings
from app.database import SessionLocal
from app.migrate import upgrade_database
from app.models import Interview, InterviewEvaluation, InterviewMessage
from app.models.interview_message import Speaker
from app.services.evaluation import resume_unfinished


def make_interview(client):
    r = client.post(f"{V1}/interviews", json={"job_role": "ML Engineer", "minutes": 5})
    return r, r.json().get("id")


class Groundwork(unittest.TestCase):
    def test_existing_database_is_adopted_without_losing_rows(self):
        path = Path(tempfile.mkdtemp()) / "old.db"
        url = f"sqlite:///{path}"
        upgrade_database(url)
        db = sqlite3.connect(path)
        db.execute("insert into users (id, email, hashed_password) values ('u1', 'old@test.io', 'x')")
        db.execute("drop table alembic_version")  # what a pre-migration database looks like
        db.commit()
        db.close()
        # Later migrations are already in this file, so only the baseline is replayed here.
        with mock.patch("app.migrate.BASELINE", "head"):
            upgrade_database(url)
        db = sqlite3.connect(path)
        self.assertEqual(db.execute("select email from users").fetchall(), [("old@test.io",)])
        self.assertEqual(db.execute("select count(*) from alembic_version").fetchone(), (1,))
        db.close()

    def test_an_empty_version_table_counts_as_not_stamped(self):
        path = Path(tempfile.mkdtemp()) / "half.db"
        url = f"sqlite:///{path}"
        upgrade_database(url)
        with sqlite3.connect(path) as db:
            db.execute("delete from alembic_version")
        with mock.patch("app.migrate.BASELINE", "head"):
            upgrade_database(url)
        with sqlite3.connect(path) as db:
            self.assertEqual(db.execute("select count(*) from alembic_version").fetchone(), (1,))

    def test_generated_secret_is_private_and_stable(self):
        path = Path(tempfile.mkdtemp()) / "secret"
        first = load_or_create_secret(path)
        self.assertGreaterEqual(len(first), 32)
        self.assertNotIn(first, PUBLIC_SECRETS)
        self.assertEqual(first, load_or_create_secret(path))

    def test_unfinished_report_is_written_after_a_restart(self):
        client = new_client()
        sign_up(client, f"r-{uuid.uuid4().hex[:8]}@test.io", "Restart")
        _, iid = make_interview(client)
        with SessionLocal() as db:
            user_id = db.get(Interview, iid).user_id
            db.add(InterviewMessage(interview_id=iid, speaker=Speaker.USER, content="I trained a model.", sequence_number=1))
            db.add(InterviewEvaluation(interview_id=iid, user_id=user_id, status="PENDING"))
            db.commit()
        with mock.patch("app.services.evaluation._call_ollama", return_value=REPORT):
            self.assertGreaterEqual(resume_unfinished(), 1)
        self.assertEqual(client.get(f"{V1}/interviews/{iid}/report/status").json()["status"], "COMPLETED")

    def test_daily_limit_and_length_cap(self):
        client = new_client()
        sign_up(client, f"l-{uuid.uuid4().hex[:8]}@test.io", "Limit")
        with mock.patch.object(settings, "max_daily_interviews_per_user", 2), \
                mock.patch.object(settings, "max_interview_duration_seconds", 120):
            r, iid = make_interview(client)
            self.assertEqual(r.status_code, 201)
            with SessionLocal() as db:
                self.assertEqual(db.get(Interview, iid).duration, 120)
            self.assertEqual(make_interview(client)[0].status_code, 201)
            blocked, _ = make_interview(client)
        self.assertEqual(blocked.status_code, 429)
        self.assertIn("limit", blocked.json()["detail"])


if __name__ == "__main__":
    unittest.main()
