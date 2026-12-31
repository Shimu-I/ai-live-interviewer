# What it asks next

**What you see.** Questions that follow from your answer, your resume and the job, and a bar that shows
how far through the topics you are.

**How it works.** A plan of topics is made from the role and the length, about one for every 2.5
minutes. Topics from your job description and resume take turns with the usual ones for the job. Plain code decides when to dig deeper, when to move on and how hard to ask; the language
model only finds the words. The part of your resume or the job description that fits best is given to
it for each question. Its reply is filtered: one question, no empty praise, nothing about its own
instructions.

**In the code:** `app/voice/director.py`, `app/services/focus.py`, `grounding.py`, `app/services/roles.py`,
`app/services/llm.py`.
**Decisions:** [0007](../decisions/0007-notes-at-the-end.md),
[0009](../decisions/0009-code-directs-the-interview.md),
[0010](../decisions/0010-word-matching-for-the-resume.md),
[0026](../decisions/0026-topics-from-your-papers.md)
