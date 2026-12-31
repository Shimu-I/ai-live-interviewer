"""The interviewer's voice. Kokoro sounds the most natural, so it is used whenever its
files are present; Piper is the fallback. Both run on this computer, free."""
import io
import logging
import threading
import wave
from dataclasses import dataclass
from functools import lru_cache

from app.config import PROJECT_ROOT, settings
from app.voice.say import pause_after, spoken

log = logging.getLogger("uvicorn.error")
VOICES_DIR = PROJECT_ROOT / "voices"
_lock = threading.Lock()


@dataclass(frozen=True)
class Interviewer:
    id: str
    name: str
    style: str
    voice: str
    lang: str = "en-us"
    speed: float = 1.0


INTERVIEWERS = [
    Interviewer("maya", "Maya", "Warm and friendly", "af_heart"),
    Interviewer("claire", "Claire", "Clear and lively", "af_bella", speed=0.97),
    Interviewer("marcus", "Marcus", "Relaxed and direct", "am_michael"),
    Interviewer("emma", "Emma", "Calm, British accent", "bf_emma", lang="en-gb"),
    Interviewer("george", "George", "Measured, British accent", "bm_george", lang="en-gb"),
]
_BY_ID = {i.id: i for i in INTERVIEWERS}


def interviewer(interviewer_id: str | None) -> Interviewer:
    return _BY_ID.get(interviewer_id or "", INTERVIEWERS[0])


@dataclass(frozen=True)
class Speech:
    wav: bytes
    seconds: float


def _kokoro_files():
    voices = VOICES_DIR / "voices-v1.0.bin"
    for name in ("kokoro-v1.0.onnx", "kokoro-v1.0.int8.onnx"):
        if (VOICES_DIR / name).is_file() and voices.is_file():
            return VOICES_DIR / name, voices
    return None


def engine_name() -> str:
    return "kokoro" if settings.tts_engine != "piper" and _kokoro_files() else "piper"


@lru_cache(maxsize=1)
def _kokoro():
    import onnxruntime
    from kokoro_onnx import Kokoro

    model, voices = _kokoro_files()
    options = onnxruntime.SessionOptions()
    options.intra_op_num_threads = settings.tts_threads
    options.log_severity_level = 3
    session = onnxruntime.InferenceSession(str(model), options, providers=["CPUExecutionProvider"])
    return Kokoro.from_session(session, str(voices))


def _wav(samples, rate: int, quiet: float) -> Speech:
    import numpy as np

    pcm = (np.clip(samples, -1, 1) * 32767).astype("<i2").tobytes() + b"\0\0" * int(rate * quiet)
    buffer = io.BytesIO()
    with wave.open(buffer, "wb") as out:
        out.setnchannels(1)
        out.setsampwidth(2)
        out.setframerate(rate)
        out.writeframes(pcm)
    return Speech(buffer.getvalue(), len(pcm) / 2 / rate)


def _piper(text: str) -> Speech:
    from app.services.tts import synthesize_speech

    data = synthesize_speech(text)
    with wave.open(io.BytesIO(data)) as w:
        return Speech(data, w.getnframes() / w.getframerate())


def speak(text: str, who: Interviewer = INTERVIEWERS[0]) -> Speech:
    line = spoken(text)
    if engine_name() == "kokoro":
        try:
            with _lock:
                samples, rate = _kokoro().create(line, voice=who.voice, speed=who.speed, lang=who.lang)
            return _wav(samples, rate, pause_after(text))
        except Exception as e:
            log.warning(f"Kokoro couldn't speak ({type(e).__name__}: {e}); using Piper for this sentence.")
    return _piper(line)


@lru_cache(maxsize=256)
def speak_cached(text: str, interviewer_id: str) -> Speech:
    """For the short fixed phrases, so they play instantly."""
    return speak(text, interviewer(interviewer_id))
