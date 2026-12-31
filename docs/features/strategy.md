# How to approach a question

![The strategy for one answer](../images/strategy.png)

**What you see.** Under every question in your report, and again when you practise it: what the
interviewer wants to find out, four steps to build your answer with, and one trap. In the report, a green step is
one your answer already had, and an orange one is what to add next time. The small labels are cues: things
to think of for this question.

It is a strategy on purpose, not an answer. An answer learned by heart sounds like one, and falls apart
at the first follow-up question.

**The five flows**

| The question asks for | Flow | Steps |
|---|---|---|
| Something you did | Tell it as a short story | Scene, what you did, why, result |
| How you would do it | Think out loud, in order | Goal, steps, why, how you'd check |
| Why you chose something | Make a choice and defend it | Choice, alternative, deciding reason, what it led to |
| What something is | Explain it, then make it real | Simply, example, why it matters, limit |
| About you | Answer, then prove it | Short answer, proof, link to the job, result |

**How it works.** Code picks the flow from the wording of the question. The four steps match the four facts
the [score](../decisions/0020-scores-from-facts.md) is made of, so following the flow is what raises it. Then the local
model adds two or three cues to each step, knowing what you talked about. The report opens as soon as it is
written; the cues follow, about ten seconds for each question. Older reports show the flow without cues. "Write this
report again" adds them.

**In the code:** `app/services/strategy.py`, `frontend/src/components/StrategyFlow.tsx`.
**Decision:** [0025](../decisions/0025-a-strategy-not-an-answer.md)
