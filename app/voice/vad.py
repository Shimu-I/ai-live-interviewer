"""Hears when someone is talking.

`SileroVad` scores each 32 ms of sound for "is this speech?" with the small Silero model
that ships inside faster-whisper. `SpeechTracker` turns those scores into moments we can
act on: speech started, a pause, speech resumed. It is plain logic, so it is unit tested.
"""
from functools import lru_cache
from pathlib import Path

FRAME = 512                      # samples per score, the size the model was trained on
SAMPLE_RATE = 16000
FRAME_SECONDS = FRAME / SAMPLE_RATE


@lru_cache(maxsize=1)
def _session():
    import faster_whisper
    import onnxruntime

    path = next((Path(faster_whisper.__file__).parent / "assets").glob("silero_vad*.onnx"))
    options = onnxruntime.SessionOptions()
    options.intra_op_num_threads = options.inter_op_num_threads = 1
    options.log_severity_level = 3
    return onnxruntime.InferenceSession(str(path), options, providers=["CPUExecutionProvider"])


class SileroVad:
    """Streaming use of the model: it remembers the sound so far between calls."""

    def __init__(self):
        import numpy as np

        self._np = np
        self._model = _session()
        self.reset()

    def reset(self) -> None:
        np = self._np
        self._h = np.zeros((1, 1, 128), dtype=np.float32)
        self._c = np.zeros((1, 1, 128), dtype=np.float32)
        self._context = np.zeros(64, dtype=np.float32)

    def __call__(self, frame) -> float:
        np = self._np
        window = np.concatenate([self._context, frame]).reshape(1, -1).astype(np.float32)
        out, self._h, self._c = self._model.run(None, {"input": window, "h": self._h, "c": self._c})
        self._context = frame[-64:]
        return float(out.reshape(-1)[0])


class SpeechTracker:
    """Events from `feed`: "start", "pause", "resume" or None. `silence` is the seconds
    since the last speech, `talking` whether the person is speaking right now."""

    def __init__(self, on: float = 0.5, off: float = 0.35, start_frames: int = 3, pause_seconds: float = 0.3):
        self.on, self.off = on, off
        self.start_frames, self.pause_seconds = start_frames, pause_seconds
        self.reset()

    def reset(self) -> None:
        self.heard = False       # anything said since the last reset
        self.talking = False
        self.paused = False
        self.silence = 0.0
        self._run = 0

    def feed(self, prob: float):
        if self.talking:
            if prob >= self.off:
                self.silence = 0.0
                return None
            self.silence += FRAME_SECONDS
            if self.silence >= self.pause_seconds:
                self.talking = False
                self.paused = True
                self._run = 0
                return "pause"
            return None

        self.silence += FRAME_SECONDS
        # One noisy frame must not count as speech, so ask for a few in a row.
        self._run = self._run + 1 if prob >= self.on else 0
        if self._run >= self.start_frames:
            event = "resume" if self.heard else "start"
            self.heard = self.talking = True
            self.paused = False
            self.silence = 0.0
            return event
        return None


class BargeIn:
    """Decides whether sound during the interviewer's turn is the candidate cutting in.
    A cough or a click is short, so speech has to be sustained."""

    def __init__(self, level: float = 0.6, seconds: float = 0.42):
        self.level = level
        self.needed = max(1, round(seconds / FRAME_SECONDS))
        self.score = 0

    def reset(self) -> None:
        self.score = 0

    def feed(self, prob: float) -> bool:
        self.score = self.score + 1 if prob >= self.level else max(0, self.score - 2)
        return self.score >= self.needed
