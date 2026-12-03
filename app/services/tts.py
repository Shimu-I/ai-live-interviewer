"""
Synthesizes the AI interviewer's voice with Piper — fast, open-source, local
neural TTS. CPU-only, no API key, no cost.

The voice is loaded once and kept in memory (much faster per sentence). If
that fails for any reason (e.g. a different piper-tts version), it falls back
to running the `piper` command for every sentence, which is slower but works.
Voice is downloaded once by scripts/setup-local-ai.sh.
"""
import io
import logging
import subprocess
import sys
import tempfile
import threading
import wave
from pathlib import Path

from fastapi import HTTPException

from app.config import settings

log = logging.getLogger("uvicorn.error")

PROJECT_ROOT = Path(__file__).resolve().parents[2]
_voice = None
_inprocess_failed = False
_lock = threading.Lock()


def _find_model():
    name = settings.piper_voice
    candidates = [
        Path(name), Path(f"{name}.onnx"), Path.cwd() / f"{name}.onnx",
        PROJECT_ROOT / f"{name}.onnx", Path.home() / ".local" / "share" / "piper" / f"{name}.onnx",
    ]
    return next((p for p in candidates if p.is_file()), None)


def _load_voice():
    global _voice
    if _voice is None:
        model = _find_model()
        if model is None:
            raise FileNotFoundError(f"voice model {settings.piper_voice}.onnx not found")
        from piper import PiperVoice
        _voice = PiperVoice.load(str(model))
    return _voice


def _synthesize_inprocess(text: str) -> bytes:
    voice = _load_voice()
    buffer = io.BytesIO()
    with wave.open(buffer, "wb") as wav_file:
        try:
            voice.synthesize_wav(text, wav_file)      # piper-tts 1.3+
        except AttributeError:
            voice.synthesize(text, wav_file)           # older piper-tts
    data = buffer.getvalue()
    if len(data) < 100:
        raise RuntimeError("Piper produced no audio")
    return data


def _synthesize_subprocess(text: str) -> bytes:
    with tempfile.TemporaryDirectory() as tmpdir:
        out_path = Path(tmpdir) / "speech.wav"
        try:
            result = subprocess.run(
                [sys.executable, "-m", "piper", "-m", settings.piper_voice, "-f", str(out_path), "--", text],
                capture_output=True, text=True, timeout=90,
            )
        except subprocess.TimeoutExpired:
            raise HTTPException(status_code=504, detail="Text-to-speech timed out.")
        if result.returncode != 0 or not out_path.exists():
            raise HTTPException(
                status_code=503,
                detail=("Piper TTS failed — usually the voice isn't downloaded yet. Run "
                        f"./scripts/setup-local-ai.sh\n\nDetails: {result.stderr.strip()[-500:]}"),
            )
        return out_path.read_bytes()


def synthesize_speech(text: str) -> bytes:
    """Returns WAV audio bytes for the given text."""
    global _inprocess_failed
    if not _inprocess_failed:
        try:
            with _lock:
                return _synthesize_inprocess(text)
        except Exception as e:
            _inprocess_failed = True
            log.warning(f"In-process Piper unavailable ({type(e).__name__}: {e}); using the piper command instead.")
    return _synthesize_subprocess(text)


def warm_up_voice() -> None:
    """Load the voice at startup so the first sentence isn't slow."""
    synthesize_speech("Ready.")
