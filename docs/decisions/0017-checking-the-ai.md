# 0017. How the AI itself is checked

**Choice:** `python evals/run.py` runs the real model on fixed interviews and checks the results
with plain rules: one question at a time, short, no empty praise, no repeats, scores that tell a
strong interview from a weak one. The results are in [EVALUATION.md](../EVALUATION.md).

**Why rules and not another AI as judge:** the only free judge here is the same small model, which
would be marking its own work.

**It found real faults the first time:** reports talked about "the candidate" instead of to
"you", guessed at confidence, and called a finished interview "cut short". Worse, a strong
interview once scored *below* a mixed one, which led to
[0020](0020-scores-from-facts.md). Each fault became a rule.

**Limits:** eleven replies and three reports. It catches a prompt that got worse; it doesn't
prove the interviewer is good. It needs Ollama and a few minutes, so it is run by hand, not in CI.
