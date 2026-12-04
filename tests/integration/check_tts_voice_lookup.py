"""Checks app/services/tts.py voice lookup, auto-download and error messages with a fake `piper`
command (no real voice needed).   Run:  python tests/integration/check_tts_voice_lookup.py"""
import os, sys, tempfile, types
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

class HTTPException(Exception):
    def __init__(self, status_code, detail=None): self.status_code, self.detail = status_code, detail
fastapi = types.ModuleType("fastapi"); fastapi.HTTPException = HTTPException; sys.modules["fastapi"] = fastapi
config = types.ModuleType("app.config"); config.settings = types.SimpleNamespace(piper_voice="en_US-lessac-medium"); sys.modules["app.config"] = config
import app.services.tts as tts

tmp = Path(tempfile.mkdtemp())
os.environ["HOME"] = str(tmp / "home")
os.chdir(tmp)                                    # a working directory that does NOT contain the voice
calls = []

def make_voice(folder):
    folder.mkdir(parents=True, exist_ok=True)
    (folder / "en_US-lessac-medium.onnx").write_bytes(b"x")
    (folder / "en_US-lessac-medium.onnx.json").write_text("{}")

class Result:
    def __init__(self, rc=0, err=""): self.returncode, self.stderr = rc, err

def reset(root):
    tts.PROJECT_ROOT, tts.VOICES_DIR = root, root / "voices"
    tts._voice, tts._inprocess_error, tts._download_tried = None, None, False
    calls.clear()

def fake_run_factory(mode):
    def fake_run(cmd, **kw):
        calls.append((cmd, kw))
        if "piper.download_voices" in cmd:
            if mode["download"] == "ok": make_voice(Path(kw["cwd"]))
            return Result(0 if mode["download"] == "ok" else 1, "" if mode["download"] == "ok" else "ConnectionError: no internet")
        out = Path(cmd[cmd.index("-f") + 1])
        if mode.get("speak", "ok") == "ok":
            out.write_bytes(b"RIFF" + b"\0" * 200); return Result(0)
        return Result(1, 'Traceback (most recent call last):\n  File "x.py", line 1\nValueError: boom from piper')
    return fake_run

# 1. voice in voices/ + server started from an unrelated folder -> found, absolute path, runs next to the voice
root = tmp / "proj1"; reset(root); make_voice(root / "voices")
tts.subprocess.run = fake_run_factory({"download": "ok"})
audio = tts.synthesize_speech("Hello there")
cmd, kw = calls[-1]
assert audio.startswith(b"RIFF")
assert str(root / "voices" / "en_US-lessac-medium.onnx") in cmd and kw["cwd"] == str(root / "voices")
assert not any("piper.download_voices" in c for c, _ in calls)
print("1 finds the voice by absolute path regardless of the working folder OK")

# 2. voice missing -> downloaded once into voices/, then used
root = tmp / "proj2"; reset(root)
tts.subprocess.run = fake_run_factory({"download": "ok"})
audio = tts.synthesize_speech("Hello"); tts.synthesize_speech("Again")
downloads = [c for c, _ in calls if "piper.download_voices" in c]
assert len(downloads) == 1 and (root / "voices" / "en_US-lessac-medium.onnx").is_file() and audio.startswith(b"RIFF")
print("2 missing voice is auto-downloaded exactly once OK")

# 3. voice missing and download fails -> clear message, no repeated download attempts
root = tmp / "proj3"; reset(root)
tts.subprocess.run = fake_run_factory({"download": "fail"})
for _ in range(2):
    try: tts.synthesize_speech("Hello"); raise SystemExit("should fail")
    except HTTPException as e: assert e.status_code == 503 and "setup-local-ai.sh" in e.detail and "en_US-lessac-medium" in e.detail
assert sum("piper.download_voices" in c for c, _ in calls) == 1
print("3 download failure gives a clear message and doesn't retry every sentence OK")

# 4. model without its .json config counts as missing (triggers re-download)
root = tmp / "proj4"; reset(root); (root / "voices").mkdir(parents=True); (root / "voices" / "en_US-lessac-medium.onnx").write_bytes(b"x")
assert tts._find_model() is None
print("4 incomplete voice (no .json) is treated as missing OK")

# 5. piper command fails -> message names the voice file, the in-process reason and Piper's last line (not a traceback)
root = tmp / "proj5"; reset(root); make_voice(root / "voices")
tts.subprocess.run = fake_run_factory({"download": "ok", "speak": "fail"})
try: tts.synthesize_speech("Hello"); raise SystemExit("should fail")
except HTTPException as e:
    assert e.status_code == 503 and "ValueError: boom from piper" in e.detail and "Traceback" not in e.detail
    assert str(root / "voices") in e.detail and "In-process error" in e.detail
print("5 Piper failures are reported concisely with the voice path OK")
print("ALL TTS VOICE-LOOKUP TESTS PASSED")
