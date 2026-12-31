# Setting up an interview

![Setting up an interview](../images/setup.png)

**What you see.** Tiles with a picture for the job, the type, the difficulty, your level and the length.
Each interviewer has a robot in their own colour, and *Listen* plays their voice. On a computer a preview
at the side shows your interviewer, your choices and a question you might get. Your resume and the job
description are optional.

Then a microphone test, and a check that the AI is ready, with the exact command to run if something is
missing.

**Length.** Pick one, or choose Custom for any number of minutes from 2 to 120. It shows about how many
topics fit.

**Limits.** The longest interview is set by `MAX_INTERVIEW_DURATION_SECONDS`, the number per day by
`MAX_DAILY_INTERVIEWS_PER_USER`.

**In the code:** `frontend/src/pages/Setup.tsx`, `components/Tiles.tsx`, `app/api/interviews.py` (`/options`, `/health`).
