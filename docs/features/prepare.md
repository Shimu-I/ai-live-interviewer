# Preparing for an interview

**What you see.** The questions that are asked for 14 jobs, open to everyone, without an account. Each
job shows its eight topics as a path. Pick one, think of your answer, then uncover what a good answer
has. Tick it off when you're ready; the ticks stay in that browser. "Your stories" and "You and them"
hold the questions that come up for every job. With an account, "Say it out loud" takes a question to
[Practice](practice.md).

**Where the questions come from.** Published lists of interview questions: hiring guides for employers,
university career services, job sites and well-known lists on GitHub. Every question links to the page
that lists it. The wording and the points of a good answer are ours. The interviewer covers the same
topics, but finds its own words.

**Changing them.** Edit `app/services/prep.py`, and keep the topics in `app/services/roles.py` in the same
order. Tests check that every topic has a question, a source and an icon.

**In the code:** `app/services/prep.py`, `app/api/interviews.py` (`/roles/{id}`),
`frontend/src/pages/Prepare.tsx`, `frontend/src/lib/prepared.ts`.
**Decision:** [0022](../decisions/0022-questions-from-published-lists.md)
