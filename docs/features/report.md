# The report

**What you see.** A score, five skills, what went well, what was missing, what to do about it, feedback
on each question, how you spoke, and the transcript. You can bookmark questions, save it as a PDF, or
delete the interview.

**How it works.** It is written in the background after the interview. First the model notes simple
facts about every answer and the code turns those into scores. Then it writes the text, with the
scores in front of it. A report that was interrupted by a restart is finished at the next start.

**In the code:** `app/services/evaluation.py`, `marking.py`, `eval_parse.py`, `metrics.py`,
`frontend/src/components/ReportView.tsx`.
**Decisions:** [0004](../decisions/0004-recover-unfinished-reports.md),
[0016](../decisions/0016-pdf-through-the-browser.md),
[0020](../decisions/0020-scores-from-facts.md). **How good is it?** [EVALUATION.md](../EVALUATION.md)
