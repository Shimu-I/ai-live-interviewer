# 0020. Scores are worked out from facts about each answer

**Problem:** asked for a score from 0 to 100, the small local model mostly copied the example
numbers in its instructions. The same strong interview got 74 with one wording and 52 with
another, and once lost to a mixed one.

**Choice** (`app/services/marking.py`): the model answers four small questions about each answer,
and the code adds up the points.

| Question | Points |
|---|---|
| Was it answered? | no 10 in total, partly 30, yes 45 |
| How much detail? | none 0, some 8, concrete 18 |
| Did you say why? | 14 |
| Is there a result? | none 0, vague 5, measured 18 |

The code also checks what the words themselves settle: a measured result needs a number in the
answer, "because" is a reason, and a handful of words is never a full answer. The total is the
average over all answers. The report's text is written afterwards and is given these marks, so
the words and the numbers fit.

**Limits**

- 95 is the highest possible score.
- It measures how well an answer is built, not whether every technical fact in it is right. The
  local model is too small to be trusted with that.
- The five skills use the model's opinion of which ones stand out, at most 12 points away from
  the total.
- If the model's notes can't be read, the report keeps the model's own scores.

**Cost:** one more short call for every five answers, about 10 to 20 seconds each on a laptop.

**Later (31 December 2026):** a real interview showed two unfair marks. What someone says after "we're almost
out of time" now counts towards the question before it, and a longer answer that shares words with the
question can't be marked "not answered". The facts are kept with the report, which shows them as icons.
