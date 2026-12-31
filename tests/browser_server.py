"""The real app with stand-ins for the models, for the browser tests in frontend/e2e.
Loud sound counts as speech, and what is heard and said is fixed.

    python tests/browser_server.py 8123
"""
import asyncio
import io
import json
import os
import sys
import tempfile
import types
import wave
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
os.environ["DATABASE_URL"] = f"sqlite:///{tempfile.mkdtemp()}/browser.db"
os.environ["JWT_SECRET"] = "browser-test-secret-long-enough-for-hs256"

import numpy as np  # noqa: E402
import uvicorn  # noqa: E402

from app import limits  # noqa: E402
from app.services.speech import Speech  # noqa: E402

QUESTIONS = ["Hi, I'm Maya. What are you working on at the moment?", "How did you check that it worked?", "What would you change next time?"]
HEARD = "I built a model that predicts which customers are about to leave, and the support team uses it every day."
REPORT = {
    "overall_score": 68, "summary": "You explained your project clearly. The results stayed general.",
    "category_scores": {"communication": 75, "role_knowledge": 66, "problem_solving": 64, "structure_clarity": 70, "examples_evidence": 58},
    "strengths": ["Clear explanation of the project"], "weaknesses": ["Few numbers"], "improvement_tips": ["End each story with a number."],
    "question_feedback": [
        {"question": "How did you check that it worked?", "answer_summary": "The team uses it.", "feedback": "Say how you measured it.", "score": 52},
        {"question": "What are you working on at the moment?", "answer_summary": "A churn model.", "feedback": "Clear and to the point.", "score": 81},
    ],
}
COACHING = {"good": "You said what it is for.", "missing": "How you measured it.", "stronger": "Recall went from [your number] to [your number].", "score": 78}


class LoudnessVad:
    def __call__(self, frame):
        return 0.95 if abs(frame).max() > 0.05 else 0.02


def speak(text, *_):
    rate, seconds = 24000, 0.25 + 0.04 * len(text.split())
    t = np.arange(int(rate * seconds)) / rate
    out = io.BytesIO()
    with wave.open(out, "wb") as f:
        f.setnchannels(1)
        f.setsampwidth(2)
        f.setframerate(rate)
        f.writeframes((np.sin(2 * np.pi * 180 * t) * 3000).astype("<i2").tobytes())
    return Speech(out.getvalue(), seconds)


async def stream(system, history, note=None, quick=False):
    await asyncio.sleep(0.1)
    yield QUESTIONS[min(sum(m["role"] == "user" for m in history), len(QUESTIONS) - 1)]


async def prime(*_):
    pass


def call_model(messages, form="json", *_):
    """The shape that is asked for says which job this is."""
    wanted = {} if form == "json" else form["properties"]
    if "plans" in wanted:
        return json.dumps({"plans": [{"step1": ["the support team"], "step2": ["customer calls", "gradient boosting"], "step3": ["easy to explain"],
                                      "step4": ["customers who stayed"]}] * wanted["plans"]["minItems"]})
    if "topics" in wanted:
        lines = [line for line in messages[-1]["content"].splitlines() if len(line.split()) > 3]
        return json.dumps({"topics": [{"topic": " ".join(line.split()[:4]).lower(), "quote": line} for line in lines[:3]]})
    return json.dumps(REPORT if form == "json" else COACHING)


for target, stand_in in {
    "app.main.warm_up_models": lambda: None, "app.voice.session.SileroVad": LoudnessVad, "app.voice.session.speak": speak, "app.voice.session.speak_cached": speak,
    "app.services.speech.speak": speak, "app.services.speech.speak_cached": speak,
    "app.services.stt.transcribe_samples": lambda audio, *_, **__: HEARD if audio.size and abs(audio).max() > 0.05 else "",
    "app.services.llm.stream_sentences": stream, "app.services.llm.prime": prime, "app.services.evaluation._call_ollama": call_model,
}.items():
    mock.patch(target, stand_in).start()

# The health check should find everything in place.
sys.modules.setdefault("faster_whisper", types.ModuleType("faster_whisper"))
tags = types.SimpleNamespace(json=lambda: {"models": [{"name": "llama3.2:latest"}]})
mock.patch("app.api.interviews.httpx", types.SimpleNamespace(get=lambda *_, **__: tags, HTTPError=OSError)).start()

from app.main import app  # noqa: E402


for limit in limits.ALL:
    limit.times = 10_000        # every test comes from the same address

if __name__ == "__main__":
    uvicorn.run(app, host="127.0.0.1", port=int(sys.argv[1]) if len(sys.argv) > 1 else 8123, log_level="warning")
