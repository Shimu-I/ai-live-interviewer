"""Runs the real app/routers/voice_local.py with stand-ins for FastAPI, the DB, the LLM and TTS.
Run from anywhere:  python tests/integration/check_stream_endpoints.py
(Run it as its own script, not via unittest discovery: it swaps modules in sys.modules.)"""
"""Runs the REAL app/routers/voice_local.py with stand-ins for FastAPI, the DB, the LLM and TTS."""
import sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
import asyncio, base64, enum, json, sys, types
from unittest.mock import MagicMock

def mod(name, **attrs):
    m = types.ModuleType(name); m.__dict__.update(attrs); sys.modules[name] = m; return m

class HTTPException(Exception):
    def __init__(self, status_code, detail=None): self.status_code, self.detail = status_code, detail
class Router:
    def post(self, *a, **k): return lambda f: f
    get = post
class Resp:
    def __init__(self, content=None, media_type=None, headers=None, **k): self.content, self.media_type, self.headers = content, media_type, headers
class Streaming:
    def __init__(self, gen, media_type=None, headers=None): self.body_iterator, self.media_type, self.headers = gen, media_type, headers

mod("fastapi", APIRouter=Router, Depends=lambda *a, **k: None, UploadFile=object, File=lambda *a, **k: None,
    HTTPException=HTTPException, Response=Resp)
mod("fastapi.responses", StreamingResponse=Streaming)
class BaseModel:
    def __init__(self, **k): self.__dict__.update(k)
mod("pydantic", BaseModel=BaseModel)
mod("sqlalchemy", func=MagicMock()); mod("sqlalchemy.orm", Session=object)
async def run_in_threadpool(fn, *a): return fn(*a)
mod("starlette"); mod("starlette.concurrency", run_in_threadpool=run_in_threadpool)

saved, sessions = [], []
class FakeSession:
    def __init__(self): self.added = []; self.itv = types.SimpleNamespace(status=IS.CREATED, started_at=None); sessions.append(self)
    def query(self, *a): return MagicMock()
    def add(self, obj): saved.append(obj)
    def get(self, cls, id): return self.itv
    def commit(self): pass
    def close(self): pass
mod("app.database", get_db=lambda: None, SessionLocal=FakeSession)
mod("app.deps", get_current_user=lambda: None)
mod("app.models"); mod("app.models.user", User=object)
class IS(str, enum.Enum):
    CREATED = "CREATED"; ACTIVE = "ACTIVE"; COMPLETED = "COMPLETED"; QUIT = "QUIT"; TIME_EXPIRED = "TIME_EXPIRED"
class Sp(str, enum.Enum):
    AI = "AI"; USER = "USER"
class Msg:
    interview_id = None; sequence_number = None
    def __init__(self, **k): self.__dict__.update(k)
class Itv:
    id = None; user_id = None
mod("app.models.interview", Interview=Itv, InterviewStatus=IS)
mod("app.models.interview_message", InterviewMessage=Msg, Speaker=Sp)
class LLMError(Exception): pass
mode = {"v": "ok"}
async def fake_stream(system_prompt, history):
    fake_stream.last = (system_prompt, history)
    if mode["v"] == "error": raise LLMError("Ollama is down")
    if mode["v"] == "empty": return
    for s in ["Welcome to the interview.", "Tell me about yourself."]:
        yield s
mod("app.services.llm", stream_sentences=fake_stream, LLMError=LLMError)
mod("app.services.prompt_builder", build_instructions=lambda i: "SYSTEM")
mod("app.services.stt", transcribe_audio=lambda p, fast=False: "x")
mod("app.services.tts", synthesize_speech=lambda text: b"RIFF" + text.encode())
import app.services.text_utils, app.services.timing  # real
import importlib.util
spec = importlib.util.spec_from_file_location("voice_local", str(ROOT / "app/routers/voice_local.py"))
vl = importlib.util.module_from_spec(spec); spec.loader.exec_module(vl)

class FakeDB:
    def __init__(self, interview, rows): self.interview, self.rows = interview, rows
    def add(self, obj): saved.append(obj)
    def commit(self): pass
    def query(self, *a):
        q = MagicMock(); q.filter.return_value = q; q.order_by.return_value = q
        q.first.return_value = self.interview; q.all.return_value = self.rows; q.scalar.return_value = 0
        return q
def interview(status=IS.CREATED, started=None, duration=600):
    return types.SimpleNamespace(id="iv1", status=status, started_at=started, duration=duration, user_id="u")
user = types.SimpleNamespace(id="u")

async def collect(resp):
    return [json.loads(l) async for l in resp.body_iterator]

async def main():
    # 1. normal turn: two sentence events with audio, then done; message saved once; interview activated
    saved.clear(); mode["v"] = "ok"
    resp = await vl.ai_turn("iv1", user, FakeDB(interview(), []))
    assert resp.media_type == "application/x-ndjson"
    events = await collect(resp)
    assert [e["type"] for e in events] == ["sentence", "sentence", "done"], events
    assert base64.b64decode(events[0]["audio"]).startswith(b"RIFF")
    assert events[2]["text"] == "Welcome to the interview. Tell me about yourself." and events[2]["wrap_up"] is False
    assert len(saved) == 1 and saved[0].content == events[2]["text"] and saved[0].speaker == Sp.AI
    assert sessions[-1].itv.status == IS.ACTIVE and sessions[-1].itv.started_at is not None
    assert fake_stream.last[1] == [], "first turn has no history"
    print("1 normal streamed turn OK")

    # 2. browser interrupts after the first sentence: delivered sentence still saved (once)
    saved.clear(); mode["v"] = "ok"
    resp = await vl.ai_turn("iv1", user, FakeDB(interview(IS.ACTIVE), []))
    first = await resp.body_iterator.__anext__()
    assert first["type"] if isinstance(first, dict) else json.loads(first)["type"] == "sentence"
    await resp.body_iterator.aclose()
    assert len(saved) == 1 and saved[0].content == "Welcome to the interview.", [s.content for s in saved]
    print("2 interrupted turn keeps what was delivered OK")

    # 3. LLM failure -> error event, nothing saved
    saved.clear(); mode["v"] = "error"
    events = await collect(await vl.ai_turn("iv1", user, FakeDB(interview(), [])))
    assert events == [{"type": "error", "detail": "Ollama is down"}] and not saved
    # 4. empty reply -> error event
    mode["v"] = "empty"
    events = await collect(await vl.ai_turn("iv1", user, FakeDB(interview(), [])))
    assert events[-1]["type"] == "error" and not saved
    print("3-4 error and empty-reply paths OK")

    # 5. history + time note reach the model; wrap-up flag set near the end
    from datetime import datetime, timedelta
    mode["v"] = "ok"
    rows = [Msg(speaker=Sp.AI, content="Q1?"), Msg(speaker=Sp.USER, content="A1")]
    started = datetime.utcnow() - timedelta(seconds=560)          # 40 s left of 600 -> inside the 60 s wrap-up window
    events = await collect(await vl.ai_turn("iv1", user, FakeDB(interview(IS.ACTIVE, started), rows)))
    assert events[-1]["wrap_up"] is True
    assert "ALMOST UP" in fake_stream.last[0] and fake_stream.last[1] == [
        {"role": "assistant", "content": "Q1?"}, {"role": "user", "content": "A1"}]
    print("5 history + wrap-up instruction OK")

    # 6. ended interview is rejected before streaming
    try:
        await vl.ai_turn("iv1", user, FakeDB(interview(IS.COMPLETED), []))
        raise SystemExit("should have been rejected")
    except HTTPException as e:
        assert e.status_code == 400
    # 7. interrupt endpoint: saves the AI line, returns audio + text header, rejects unknown kinds
    saved.clear()
    r = await vl.interrupt("iv1", vl.InterruptIn(kind="time_up"), user, FakeDB(interview(IS.ACTIVE), []))
    text = base64.b64decode(r.headers["X-AI-Text-Base64"]).decode()
    assert "sorry" in text.lower() and r.media_type == "audio/wav" and len(saved) == 1 and saved[0].content == text
    saved.clear()
    r = await vl.interrupt("iv1", vl.InterruptIn(kind="closing"), user, FakeDB(interview(IS.ACTIVE), []))
    text = base64.b64decode(r.headers["X-AI-Text-Base64"]).decode()
    assert "thank" in text.lower() and "sorry" not in text.lower() and len(saved) == 1 and saved[0].content == text
    saved.clear()
    r = await vl.interrupt("iv1", vl.InterruptIn(kind="wrap_up"), user, FakeDB(interview(IS.ACTIVE), []))
    assert r.media_type == "audio/wav" and len(saved) == 1
    try:
        await vl.interrupt("iv1", vl.InterruptIn(kind="bogus"), user, FakeDB(interview(IS.ACTIVE), []))
        raise SystemExit("bogus kind accepted")
    except HTTPException as e:
        assert e.status_code == 400
    print("6-7 ended-interview guard and interrupt endpoint OK")
    print("ALL ENDPOINT TESTS PASSED")

asyncio.run(main())
