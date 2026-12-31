# The report

**What you see.** Pictures first, with the words next to them: your score, a column for each answer, your
five skills as a shape, what went well and what was missing, and the next steps. Each question shows
what your answer had (an answer, details, a reason, a result) with written feedback, and
[how to approach it](strategy.md) next time. Then how long and
how you spoke, and the transcript. Pick a column to jump to that answer. You can bookmark questions, save it as a PDF, or
delete the interview. "Write this report again" gives you a fresh one if something looks wrong.

**How it works.** It is written in the background after the interview. First the model notes simple
facts about every answer and the code turns those into scores. Then it writes the text, with the
scores in front of it. A report that was interrupted by a restart is finished at the next start.

**In the code:** `app/services/evaluation.py`, `marking.py`, `eval_parse.py`, `metrics.py`,
`frontend/src/components/ReportView.tsx`, `reportCharts.tsx`.
**Decisions:** [0004](../decisions/0004-recover-unfinished-reports.md),
[0016](../decisions/0016-pdf-through-the-browser.md),
[0020](../decisions/0020-scores-from-facts.md). **How good is it?** [EVALUATION.md](../EVALUATION.md)
