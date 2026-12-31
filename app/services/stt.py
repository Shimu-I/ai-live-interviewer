"""Turns the candidate's speech into text with faster-whisper, on this computer.

Two modes: the final transcript (accurate, beam search), and "fast" ones for the words that
appear while someone is still talking.
"""
import threading
from functools import lru_cache

from app.config import settings

SAMPLE_RATE = 16000
SILENCE_RMS = 0.002  # quieter than this is treated as silence (avoids "Thank you." hallucinations)
_lock = threading.Lock()  # one transcription at a time on the shared model


@lru_cache(maxsize=1)
def _get_model():
    # Imported lazily so the rest of the site works even before this is installed.
    from faster_whisper import WhisperModel
    options = dict(device="cpu", compute_type="int8", cpu_threads=6)
    try:        # without this it asks Hugging Face for a newer version at every start
        return WhisperModel(settings.whisper_model, local_files_only=True, **options)
    except Exception:       # not downloaded yet
        return WhisperModel(settings.whisper_model, **options)


def transcribe_samples(audio, fast: bool = False, vocabulary: str | None = None) -> str:
    """Text for 16 kHz mono samples. `vocabulary` lists words to expect (tools, names),
    which helps with terms a small model would otherwise mishear."""
    import numpy as np

    if audio.size < SAMPLE_RATE * 0.3 or float(np.sqrt(np.mean(np.square(audio)))) < SILENCE_RMS:
        return ""
    model = _get_model()
    with _lock:
        segments, _info = model.transcribe(
            audio,
            language="en",
            beam_size=1 if fast else 5,
            vad_filter=False,
            condition_on_previous_text=False,
            without_timestamps=True,
            hotwords=vocabulary or None,
        )
        return " ".join(seg.text.strip() for seg in segments).strip()
