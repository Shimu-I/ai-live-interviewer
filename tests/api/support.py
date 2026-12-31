"""Shared by the API tests: runs the real app in-process on a temporary SQLite file. Import
this before anything from `app`. No Ollama, Whisper or voice model is needed.

    python -m unittest discover -s tests/api -t . -p "check_*.py" -v
"""
import json
import os
import tempfile

_TMP = tempfile.mkdtemp(prefix="ali-test-")
os.environ["DATABASE_URL"] = f"sqlite:///{_TMP}/test.db"
os.environ["JWT_SECRET"] = "test-secret-that-is-long-enough-for-hs256"

from fastapi.testclient import TestClient  # noqa: E402  (imported after the environment is set)

from app import limits  # noqa: E402
from app.main import app  # noqa: E402

V1 = "/api/v1"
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
    for limit in limits.ALL:        # every test client has the same address
        limit.clear()
    return TestClient(app, follow_redirects=False)


def sign_up(client, email, name):
    r = client.post(f"{V1}/auth/signup", json={"email": email, "password": PASSWORD, "full_name": name})
    assert r.status_code == 201, (r.status_code, r.text[:300])
