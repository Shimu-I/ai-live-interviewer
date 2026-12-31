"""Runs the real app/services/evaluation.py with a fake DB and a fake Ollama.
Run:  python tests/integration/check_evaluation_runner.py"""
import sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
import enum, json, types
from unittest.mock import MagicMock

def mod(name, **attrs):
    m = types.ModuleType(name); m.__dict__.update(attrs); sys.modules[name] = m; return m
mod("httpx", Client=object, Timeout=lambda *a, **k: None, ConnectError=type("ConnectError", (Exception,), {}))
mod("app.config", settings=types.SimpleNamespace(ollama_host="http://x", ollama_model="llama3.2", ollama_eval_model=""))

mod("app.services.practice", save_weak_answers=lambda *a: 0)      # has its own tests

class Sp(str, enum.Enum):
    AI = "AI"; USER = "USER"
class Model:
    interview_id = None; sequence_number = None
class Interview(Model): pass
class Message(Model): pass
class Evaluation(Model): pass
ev_row = types.SimpleNamespace(status="PENDING", error=None, speaking_metrics=None, summary=None, overall_score=None)
itv = types.SimpleNamespace(id="iv1", job_role="Data Scientist", experience_level="Junior",
                            interview_type=types.SimpleNamespace(value="MIXED"), duration=600,
                            status=types.SimpleNamespace(value="QUIT"))
msgs = []

class Chain:
    def __init__(self, rows): self.rows = rows
    def filter(self, *a): return self
    def order_by(self, *a): return self
    def first(self): return self.rows[0] if self.rows else None
    def all(self): return self.rows
class FakeDB:
    committed = 0; rolled = 0
    def get(self, cls, id): return itv
    def query(self, cls): return Chain(msgs if cls is Message else [ev_row])
    def commit(self): FakeDB.committed += 1
    def rollback(self): FakeDB.rolled += 1
    def close(self): pass
mod("app.database", SessionLocal=FakeDB)
mod("app.models.interview", Interview=Interview)
mod("app.models.interview_message", InterviewMessage=Message, Speaker=Sp)
mod("app.models.interview_evaluation", InterviewEvaluation=Evaluation)
import app.services.evaluation as ev

GOOD = json.dumps({"overall_score": 64, "category_scores": {"communication": 70, "role_knowledge": 55, "problem_solving": 60,
        "structure_clarity": 65, "examples_evidence": 50}, "summary": "Decent.", "strengths": ["Clear"],
        "weaknesses": ["Thin examples"], "improvement_tips": ["Use STAR"], "question_feedback": []})
def M(who, text): return types.SimpleNamespace(speaker=Sp(who), content=text)

# 1. no spoken answers -> SKIPPED, no model call
msgs[:] = [M("AI", "Hi, tell me about yourself.")]
ev._call_ollama = lambda m, *_: (_ for _ in ()).throw(AssertionError("must not call the model"))
ev.run_evaluation("iv1")
assert ev_row.status == "SKIPPED" and ev_row.overall_score is None and "nothing to evaluate" in ev_row.summary
print("1 skipped when nothing was answered OK")

# 2. good report -> COMPLETED, mirrored onto the interview row, metrics computed
msgs[:] = [M("AI", "Tell me about yourself."), M("USER", "I am a junior data scientist, basically a student."), M("AI", "Why us?"), M("USER", "(no speech detected)")]
ev_row.status = "PENDING"; prompts = []
ev._call_ollama = lambda m, form="json", *_: "" if form != "json" else (prompts.append(m), GOOD)[1]
ev.run_evaluation("iv1")
assert ev_row.status == "COMPLETED" and ev_row.overall_score == 64 and ev_row.category_scores["role_knowledge"] == 55
assert itv.overall_score == 64 and itv.improvement_areas == ["Thin examples"] and itv.conversation_summary == "Decent."
assert ev_row.speaking_metrics["answers_given"] == 1 and ev_row.speaking_metrics["skipped_answers"] == 1
assert "Candidate: I am a junior data scientist" in prompts[0][1]["content"] and "ended it early" in prompts[0][1]["content"]
print("2 completed report stored and mirrored OK")

# 3. first reply is junk, second is valid -> retried once and succeeds
ev_row.status = "PENDING"; replies = iter(["Great interview!!", GOOD]); calls = []
ev._call_ollama = lambda m, form="json", *_: "" if form != "json" else (calls.append(len(m)), next(replies))[1]
ev.run_evaluation("iv1")
assert ev_row.status == "COMPLETED" and calls == [2, 4]
print("3 retry after unusable output OK")

# 4. always junk -> FAILED with a readable error; the job can be run again afterwards
ev_row.status = "PENDING"; ev._call_ollama = lambda m, *_: "no json here"
ev.run_evaluation("iv1")
assert ev_row.status == "FAILED" and "couldn't be read" in ev_row.error and FakeDB.rolled >= 1
ev_row.status = "PENDING"; ev._call_ollama = lambda m, *_: GOOD
ev.run_evaluation("iv1")
assert ev_row.status == "COMPLETED" and not ev._running
print("4 failure recorded, retry works, no stuck lock OK")

# 5. Ollama down -> FAILED
ev_row.status = "PENDING"
def boom(*_): raise RuntimeError("Couldn't reach Ollama at http://x. Is it running?")
ev._call_ollama = boom
ev.run_evaluation("iv1")
assert ev_row.status == "FAILED" and "Ollama" in ev_row.error
print("5 Ollama unavailable -> FAILED with message OK")
print("ALL EVALUATION TESTS PASSED")
