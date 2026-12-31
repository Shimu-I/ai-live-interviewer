# Setting up an interview

![Setting up an interview](../images/setup.png)

**What you see.** Tiles with a picture for the job, the type, the difficulty, your level and the length.
Each interviewer has a robot in their own colour, and *Listen* plays their voice. On a computer a preview
at the side shows your interviewer, your choices and a question you might get.

**Your resume and the job description** (optional). Upload a PDF, Word or text file, drop it on the box, or
paste the text. After some seconds you see what the interviewer can ask about, each with the line it comes from.
Leave out what you don't want with the cross.

![Topics from a resume and a job description](../images/papers.png)

Then a microphone test, and a check that the AI is ready, with the exact command to run if something is
missing.

**Length.** Pick one, or choose Custom for any number of minutes from 2 to 120. It shows about how many
topics fit.

**Limits.** The longest interview is set by `MAX_INTERVIEW_DURATION_SECONDS`, the number per day by
`MAX_DAILY_INTERVIEWS_PER_USER`.

**In the code:** `frontend/src/pages/Setup.tsx`, `components/Tiles.tsx`, `components/YourPapers.tsx`, `app/api/interviews.py`
(`/options`, `/health`, `/documents/text`, `/topics`), `app/services/documents.py`, `focus.py`.
**Decision:** [0026](../decisions/0026-topics-from-your-papers.md)
