# 0001. Latest package versions, pinned exactly

**Choice:** move every Python package to its newest release and pin the exact version.

**Why:** the packages were well behind (FastAPI 0.115, now 0.170). `faster-whisper` and
`piper-tts` were not pinned at all, so two installs could behave differently.

**What had to change:** the old `TemplateResponse(name, {"request": ...})` call no longer
works, `datetime.utcnow()` is deprecated (replaced by `app/clock.py`), and start-up code
moved from `on_event` to a lifespan handler.

**Cost:** upgrades are now a deliberate step. Change the version, run the tests, commit.
