# Changelog

All notable changes to this project are logged here, most recent first.

## [2.3.0] — 31 December 2026
- **How to approach it:** every question in the report, and on the Practice page, has a strategy: what the
  interviewer wants to see, four steps, cues and a trap. It shows which steps your answer already had.
- **Your resume and job description:** upload a PDF, Word or text file. You see which topics the interviewer takes from
  them and can leave some out. Skills that are only in the job ad now come up too.

## [2.2.0] — 31 December 2026
- **One menu:** the same bar in the same place on every page. It stays there when you scroll. The
  menu at the side is gone, so the pages have more room.
- **Larger on large screens:** text, buttons and pictures grow with the window, a quarter larger at
  1920 pixels wide.
- **A new start page:** one lively screen. Pick a job and its topics stand around the robot; press one
  and it asks that question. The light follows the pointer and the waves follow the voices. Below it,
  three examples to click through. The long sections are gone.
- **New interview page:** jobs, type, difficulty, level and length are picture tiles, and a preview shows
  the interview as you put it together.
- **Interviewers:** each has a colour of their own, on every page.
- **One look:** every page starts with the same green stage and uses the same cards, tiles and tabs.
- **Interview:** the robot fits the space that is left, so it can't cover the question.

## [2.1.0] — 31 December 2026
- **Prepare:** real interview questions for 14 jobs with links to their sources, without logging in.
- **Custom length:** 2 to 120 minutes.
- **Menu:** on every page after logging in, also during an interview.
- **Report:** charts and signs next to the written feedback, and "Write this report again".
- **Fixed:** words said after the time warning were marked as a failed question, and a longer answer
  could be marked as not answered.

## [2.0.0] — 31 December 2026
Everything in [docs/PROGRESS.md](docs/PROGRESS.md), in short:
- A natural voice (Kokoro) and hands-free conversation with interruptions, instead of push-to-talk.
- An interviewer that follows a plan, digs deeper and uses your resume.
- All pages rebuilt in React with one design, light and dark, for phone and desktop.
- Practice for weak and bookmarked questions, and reports as PDF.
- Scores worked out from facts about each answer.
- Limits, security headers, database migrations and a private login secret. **Log in again once.**
- Browser tests, a check of the AI itself, Docker, and an MIT licence.

## [Change] — Dashboard: visuals instead of walls of text
- The "Where you're lacking" / "How to grow stronger" / strengths lists are replaced by:
  - **Skill radar** (SVG): your five skills as a shape, average plus a dashed line for your latest interview.
  - **Your focus plan**: your three weakest skills with a progress bar, a next goal and one short action each.
  - **Your strengths**: chips (with "x3" = in three interviews) instead of paragraphs.
  - **What keeps coming up**: similar feedback from all your reports grouped into up to four cards
    ("3 of 4 interviews"), each with a one-line headline and one tip; the full sentences are behind
    "See all feedback".
- Grouping is done with keywords (`analytics.classify`), not the AI, so it is instant and testable.
- About 40% less text is visible in that area, on the sample from the user's own report data.

## [Change] — At time up, finish your answer first
- The "time is almost up, let's wrap up" interruption is unchanged: it still cuts in, even mid-answer.
- At zero the interviewer no longer cuts a candidate off mid-answer. A banner asks you to finish and
  click Stop; your answer is saved and the interviewer concludes with a thank-you ("closing"), then the
  interview ends as TIME_EXPIRED. A very long answer is still cut off politely after 120 seconds
  (`GRACE_SECONDS`) with the old "sorry, we're out of time" line ("time_up").
- If nothing is in progress at zero, the interviewer concludes at once; if the interviewer is speaking,
  it finishes its turn first.
- `/interrupt` accepts a third kind, `closing`. The browser simulation test now covers four cases.


## [Fix] — "Unable to find voice: en_US-lessac-medium"
- The Piper voice is now looked up in a dedicated `voices/` folder (plus the project root, the
  current folder and ~/.local/share/piper) and passed to Piper by absolute path, so it no longer
  depends on which folder the server was started from.
- If the voice is missing the app downloads it by itself (once; needs internet), including at startup.
- Speech errors now say which voice file was used and what Piper actually reported.
- `scripts/setup-local-ai.sh` downloads the voice into `voices/`.

## [Step 3] — Live streaming, time awareness, performance reports, per-user dashboard
- Interviewer replies stream sentence by sentence (LLM -> sentence splitter -> Piper); words appear
  one at a time in step with the voice. Piper now stays loaded in memory (falls back to the command).
- Live word-by-word draft transcription of the candidate while speaking (`partial-transcript`).
- Wrap-up warning at ~15% time left and "sorry, out of time" cutoff at zero, including mid-answer;
  time remaining is also given to the AI each turn.
- End-of-interview AI evaluation (scores, verdict, strengths, weaknesses, tips, per-question
  feedback, speaking metrics) written in the background and stored in `interview_evaluations`.
- `/dashboard` (per user): totals, practice minutes, score trend, skill breakdown, weak areas,
  tips, role stats, activity/streak, filterable history. `/interviews/{id}/report` with
  `.md`/`.txt` transcript downloads. Login/signup now land on the dashboard.
- `/end` is idempotent; interviews are evaluated once. New optional `OLLAMA_EVAL_MODEL`.
- Added unit, integration and browser-logic tests under `tests/`.

## [Fix] — Speech-to-text crash: "open() got an unexpected keyword argument 'metadata_errors'"
- faster-whisper's built-in audio decoder passes an option some PyAV versions reject. The app now
  decodes the recording itself (basic PyAV calls, ffmpeg as fallback) and gives Whisper the raw audio.

## [Fix] — Show real speech-to-text errors
- Transcription failures now return the actual error (and log a traceback) instead of a bare
  "Internal Server Error"; empty/too-short recordings get a clear message; the page shows the
  server's message text rather than raw JSON.

## [Fix] — 0.0.0.0 blocks the microphone
- The server now listens on 127.0.0.1 (uvicorn prints a working link), and any request
  arriving via 0.0.0.0 is automatically redirected to localhost. Log in again after the redirect
  (cookies are per-address).

## [Fix] — Ending an interview
- "End interview" now asks for confirmation, stops the mic/audio, and ignores any AI reply
  still in flight. An "Interview ended" panel shows time spent and answers given, with a
  "Start a new interview" button (also shown when time runs out). Added a Cancel link before beginning.

## [Fix] — Speed, custom duration, layout, mic diagnostics
- Faster replies: interviewer turns capped to 1-3 short sentences (`prompt_builder.py`,
  `num_predict`), model kept loaded (`keep_alive`), LLM + speech-to-text preloaded at
  startup, and per-turn timings (LLM / TTS / STT) logged in the terminal.
- Setup page: added 30/45/60 min presets and a custom-minutes field (1-120).
- Live interview page: transcript now sits to the right of the orb (stacks on narrow screens).
- Mic errors now say exactly why (wrong address, permission blocked, no mic, mic in use).

## [Step 2b] — Free local voice stack (replaces paid OpenAI Realtime as default)
- New default voice pipeline: Ollama (LLM) + faster-whisper (STT) + Piper (TTS),
  all local, no API keys, no cost.
- Added `app/services/{llm,stt,tts}.py` and `app/routers/voice_local.py`.
- Rewrote `voice.js` / `interview_live.html` to push-to-talk.
- Added `scripts/setup-local-ai.sh`; updated `.env.example`, `requirements.txt`,
  `app/config.py` (removed OpenAI settings, added Ollama/Whisper/Piper).
- OpenAI Realtime files kept but unused.

## [Fix] — Nav bar not sticky, mismatched pill spacing
- Nav bar now uses `position: sticky` so it stays visible while scrolling.
- Fixed a CSS bug where `label:first-of-type { margin-top: 0; }` — meant only
  to tighten spacing above the first field label in a form — was also
  matching the first pill in every button group (Technical / Easy / 1 min),
  giving those three a different margin than their siblings and making them
  look like a different shape. Scoped the rule to `.card > form >
  label:first-of-type` and gave `.pill` its own explicit `margin: 0`, spaced
  instead by `.button-group`'s `gap`.
- Note: the "can't access microphone" error is not a code bug — browsers only
  allow mic access on `localhost`/`127.0.0.1`, not on `0.0.0.0`. Always open
  the app at `http://localhost:8000`, never `http://0.0.0.0:8000`.

## [Fix] — Signup/login 500 error (passlib + bcrypt incompatibility)
- `passlib` (unmaintained) runs an internal self-test on its bcrypt backend
  that crashes with newer `bcrypt` versions (4.1+): `AttributeError: module
  'bcrypt' has no attribute '__about__'`, which then surfaces as `ValueError:
  password cannot be longer than 72 bytes` on the very first signup/login.
- Replaced `passlib` with direct calls to the `bcrypt` library in
  `app/security.py` (`bcrypt.hashpw` / `bcrypt.checkpw`) — simpler and avoids
  this entire class of bug. Removed `passlib` from `requirements.txt`, pinned
  `bcrypt==4.2.1`.

## [Step 2] — Live Voice Interview
- Added the actual live voice interview: mic capture, WebRTC connection proxied
  through the backend to OpenAI's Realtime API (`/v1/realtime/calls`), an
  animated voice orb (idle/connecting/listening/thinking/speaking/finished/
  error), a live transcript saved to the database as it streams in, and a
  countdown timer that auto-ends the interview at zero.
- Added `app/services/prompt_builder.py` (layered interviewer system prompt)
  and `app/services/realtime_session.py` (server-side SDP proxy — the OpenAI
  key never reaches the browser).
- Added `app/routers/realtime.py` and two new endpoints on the interviews
  router: `POST .../messages` and `POST .../end`.
- `interview_ready.html` now links straight into the live interview.
- Requires `OPENAI_API_KEY` (with Realtime API access) in `.env`.

## [Stack Pivot + Step 1] — Python-first rebuild, Landing/Auth/Setup
- **Pivoted the whole stack to Python**: FastAPI + SQLAlchemy (SQLite) + Jinja2,
  replacing the original Next.js/NestJS/Prisma plan. Removed `frontend/`,
  `backend/`, `docker/`; added `app/` (the FastAPI project) and `tests/`.
- Applied forest green, minimal UI theme.
- Added SQLAlchemy models: `User`, `Interview`, `InterviewMessage`,
  `PracticeQuestion`, `QuestionBookmark`, `AnalyticsSnapshot`.
- Added cookie/JWT auth (`security.py`, `deps.py`) — signup, login, logout.
- Added landing page, interview setup page (job role / experience / type /
  difficulty / duration / optional JD & resume), and interview creation
  (saves to DB, status `CREATED`).
- Added `scripts/setup.sh` and `scripts/run.sh` for local dev.
- Verified: all Python files pass `py_compile` (no runtime test possible in this
  sandbox — no network to install packages — so test it locally with the
  commands in the README).

## [Step 0] — Project Foundation
- Created master project folder structure (`frontend/`, `backend/`, `python/`,
  `scripts/`, `updates/`, `backups/`, `docs/`, `docker/`).
- Added `README.md` as the living architecture + roadmap + progress tracker.
- Added `docs/spec-interview-architecture.md`, `docs/spec-dashboard.md`,
  `docs/dev-workflow.md` consolidating both source planning conversations in full.
- Added the update tooling: `scripts/create-update.sh`, `scripts/install-update.sh`.
- Added `.env.example`, `.gitignore`.
- No application code yet — this is the foundation step only.
