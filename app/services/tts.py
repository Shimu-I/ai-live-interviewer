"""
Synthesizes the AI interviewer's voice with Piper — fast, open-source, local
neural TTS. CPU-only, no API key, no cost.

The voice file lives in the project's `voices/` folder. If it can't be found
the app downloads it once by itself (needs internet that one time), so the
interview no longer depends on which folder the server was started from.

The voice is kept loaded in memory for speed. If that fails (e.g. a different
piper-tts version), it falls back to running the `piper` command per sentence.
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
VOICES_DIR = PROJECT_ROOT / "voices"

_voice = None
_inprocess_error = None   # why in-process synthesis was switched off (shown in errors)
_download_tried = False
_lock = threading.Lock()


def _candidates(name: str):
    return [
        Path(name), Path(f"{name}.onnx"),
        VOICES_DIR / f"{name}.onnx",
        PROJECT_ROOT / f"{name}.onnx",
        Path.cwd() / f"{name}.onnx",
        Path.home() / ".local" / "share" / "piper" / f"{name}.onnx",
    ]


def _find_model():
    """A voice needs both its .onnx model and the .onnx.json config next to it."""
    for path in _candidates(settings.piper_voice):
        if path.is_file() and Path(f"{path}.json").is_file():
            return path.resolve()
    return None


def _download_voice() -> None:
    """Fetch the voice into voices/ — tried once per server run."""
    global _download_tried
    if _download_tried:
        return
    _download_tried = True
    VOICES_DIR.mkdir(parents=True, exist_ok=True)
    log.info(f"Piper voice '{settings.piper_voice}' not found; downloading it into {VOICES_DIR} ...")
    try:
        result = subprocess.run(
            [sys.executable, "-m", "piper.download_voices", settings.piper_voice],
            cwd=str(VOICES_DIR), capture_output=True, text=True, timeout=900,
        )
        if result.returncode != 0:
            log.warning(f"Voice download failed: {_last_line(result.stderr)}")
    except Exception as e:
        log.warning(f"Voice download failed: {type(e).__name__}: {e}")


def _last_line(text: str) -> str:
    lines = [line.strip() for line in (text or "").splitlines() if line.strip()]
    return (lines[-1] if lines else "no details")[:300]


def _ensure_model():
    model = _find_model()
    if model is None:
        _download_voice()
        model = _find_model()
    return model


def _load_voice(model: Path):
    global _voice
    if _voice is None:
        from piper import PiperVoice
        _voice = PiperVoice.load(str(model))
    return _voice


def _synthesize_inprocess(model: Path, text: str) -> bytes:
    voice = _load_voice(model)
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


def _synthesize_subprocess(model: Path, text: str) -> bytes:
    with tempfile.TemporaryDirectory() as tmpdir:
        out_path = Path(tmpdir) / "speech.wav"
        try:
            result = subprocess.run(
                [sys.executable, "-m", "piper", "-m", str(model), "-f", str(out_path), "--", text],
                cwd=str(model.parent), capture_output=True, text=True, timeout=90,
            )
        except subprocess.TimeoutExpired:
            raise HTTPException(status_code=504, detail="Text-to-speech timed out.")
        if result.returncode != 0 or not out_path.exists():
            why = f" In-process error: {_inprocess_error}." if _inprocess_error else ""
            raise HTTPException(
                status_code=503,
                detail=(f"Piper couldn't speak. Voice file: {model}.{why} Piper said: {_last_line(result.stderr)}. "
                        "If it keeps happening, run ./scripts/setup-local-ai.sh"),
            )
        return out_path.read_bytes()


def synthesize_speech(text: str) -> bytes:
    """Returns WAV audio bytes for the given text."""
    global _inprocess_error
    model = _ensure_model()
    if model is None:
        raise HTTPException(
            status_code=503,
            detail=(f"The Piper voice '{settings.piper_voice}' isn't downloaded and couldn't be fetched "
                    "automatically (it needs internet once). Run ./scripts/setup-local-ai.sh, then try again."),
        )
    if _inprocess_error is None:
        try:
            with _lock:
                return _synthesize_inprocess(model, text)
        except Exception as e:
            _inprocess_error = f"{type(e).__name__}: {e}"[:300]
            log.warning(f"In-process Piper unavailable ({_inprocess_error}); using the piper command instead.")
    return _synthesize_subprocess(model, text)


def warm_up_voice() -> None:
    """Load (and if needed download) the voice at startup so the first sentence isn't slow."""
    synthesize_speech("Ready.")
