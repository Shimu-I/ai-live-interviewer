# Setting up an interview

**What you see.** Two steps: what to practise (role, level, length, resume, job description) and who
with. Then a microphone test, and a check that the AI is ready, with the exact command to run if
something is missing.

**Limits.** The longest interview is set by `MAX_INTERVIEW_DURATION_SECONDS`, the number per day by
`MAX_DAILY_INTERVIEWS_PER_USER`.

**In the code:** `frontend/src/pages/Setup.tsx`, `app/api/interviews.py` (`/options`, `/health`).
