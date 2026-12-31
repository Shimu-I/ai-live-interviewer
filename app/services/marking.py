"""Where the scores in a report come from.

A small model is bad at picking a number between 0 and 100: it tends to copy the example in
its instructions. It is much better at small questions about one answer. So the model notes
what is in each answer, and the score is worked out here. No database, no network.
"""
import json
import re

from app.services.metrics import is_real_answer
from app.services.text_utils import INTERRUPT_TEXTS
from app.voice.turns import wants_repeat, words

BATCH = 5                    # answers per call; more and the model starts mixing them up

PROMPT = """You check answers from a job interview for the role of {role}. For every numbered answer, note only what is really in it. Do not be kind and do not guess.

- "answered": "no" if it is empty, "I don't know", or says nothing about the question. "partly" if it touches the question but stays thin or uncertain. "yes" if it really answers it.
- "detail": "none" if it could be said about any project. "some" if it names a tool, method or fact. "specific" if it describes concretely what was done, so that you could picture it.
- "reason": true only if it explains WHY something was chosen, happened or matters.
- "result": "none", "vague" ("it worked", "pretty good"), or "measured" (a number, a limit or a clear before and after)."""

ANSWERED = {"no": 10, "partly": 30, "yes": 45}
DETAIL = {"none": 0, "some": 8, "specific": 18}
RESULT = {"none": 0, "vague": 5, "measured": 18}
REASON = 14

_NUMBER = re.compile(
    r"\d|\b(two|three|four|five|six|seven|eight|nine|ten|eleven|twelve|fifteen|twenty|thirty|forty|fifty|sixty|seventy|eighty|ninety|"
    r"hundred|thousand|million|half|twice|double[ds]?|percent)\b", re.I)
_CLOCK = {text for texts in INTERRUPT_TEXTS.values() for text in texts}      # said because of the time; not questions
_COMMON = set("a about and are at be can could did do does for from had has have how i in into is it me my of on one or our so some tell "
              "that the their them there they this to was we were what when where which who why will with would you your".split())
_WHY = re.compile(r"\b(because|so that|that'?s why|which is why|in order to|the reason)\b", re.I)


def question_answers(pairs) -> list[tuple[str, str]]:
    """[("AI"|"USER", text), ...] -> [(question, answer)]. Leaves out asking to repeat.
    What is said after "we're almost out of time" still belongs to the question before it."""
    out, question = [], ""
    for who, text in pairs:
        text = (text or "").strip()
        if who == "AI":
            question = question if text in _CLOCK else text
        elif text and not wants_repeat(text):
            if out and out[-1][0] == question:
                out[-1] = (question, f"{out[-1][1]} {text}")
            else:
                out.append((question, text))
    return out


def build_messages(role: str, batch) -> list[dict]:
    listed = "\n\n".join(f"{i}. Question: {q[:400]}\nAnswer: {a[:1500]}" for i, (q, a) in enumerate(batch, 1))
    return [{"role": "system", "content": PROMPT.format(role=role)}, {"role": "user", "content": listed}]


def reply_schema(count: int) -> dict:
    item = {
        "number": {"type": "integer"}, "answered": {"enum": list(ANSWERED)}, "detail": {"enum": list(DETAIL)},
        "reason": {"type": "boolean"}, "result": {"enum": list(RESULT)},
    }
    answers = {"type": "array", "minItems": count, "maxItems": count,
               "items": {"type": "object", "properties": item, "required": list(item)}}
    return {"type": "object", "properties": {"answers": answers}, "required": ["answers"]}


def read_notes(raw: str, batch) -> list[dict]:
    """The model's notes, corrected where the words themselves settle it. ValueError if unusable."""
    try:
        notes = json.loads(raw)["answers"]
        if len(notes) != len(batch):
            raise ValueError("A note is missing.")
        return [_check(n, q, a) for n, (q, a) in zip(notes, batch)]
    except (KeyError, TypeError, AttributeError, json.JSONDecodeError) as e:
        raise ValueError(f"The notes couldn't be read: {e!r}")


def _check(note: dict, question: str, answer: str) -> dict:
    n = {"answered": note["answered"], "detail": note["detail"], "reason": bool(note["reason"]), "result": note["result"]}
    if n["answered"] not in ANSWERED or n["detail"] not in DETAIL or n["result"] not in RESULT:
        raise ValueError("Unknown note.")
    if not is_real_answer(answer):
        n["answered"] = "no"
    elif n["answered"] == "no" and len(words(answer)) >= 25 and _content(question) & _content(answer):
        n["answered"] = "partly"            # a long answer about the same thing is not "no answer"
    if n["result"] == "measured" and not _NUMBER.search(answer):
        n["result"] = "vague"
    n["reason"] = n["reason"] or bool(_WHY.search(answer))
    if len(words(answer)) < 12:              # too short to describe or explain anything
        n["detail"] = "none" if n["detail"] == "none" else "some"
        n["answered"] = "partly" if n["answered"] == "yes" else n["answered"]
    return n


def _content(text: str) -> set:
    return set(words(text.lower())) - _COMMON


def score(note: dict) -> int:
    if note["answered"] == "no":
        return ANSWERED["no"]
    return ANSWERED[note["answered"]] + DETAIL[note["detail"]] + RESULT[note["result"]] + REASON * note["reason"]


def describe(note: dict) -> str:
    if note["answered"] == "no":
        return "not answered"
    return ", ".join([
        {"yes": "answered", "partly": "only partly answered"}[note["answered"]],
        {"none": "no detail", "some": "some detail", "specific": "concrete detail"}[note["detail"]],
        "gave a reason" if note["reason"] else "gave no reason",
        {"none": "no result", "vague": "vague result", "measured": "measured result"}[note["result"]],
    ])


def for_the_writer(answers, notes) -> str:
    """The marks as text, so that what the report says fits its scores."""
    return "\n".join(f"- {q[:200]} -> {score(n)}/100 ({describe(n)})" for (q, _), n in zip(answers, notes))


def apply(result: dict, answers, notes) -> dict:
    """Puts the worked-out scores into a parsed report."""
    marks = [score(n) for n in notes]
    overall = round(sum(marks) / len(marks))
    given = result["category_scores"]
    middle = sum(given.values()) / len(given)
    # The model says which skills stand out; the marks say how good the interview was.
    skills = {k: _bound(overall + max(-12, min(12, v - middle))) for k, v in given.items()}
    proof = sum((DETAIL[n["detail"]] + RESULT[n["result"]]) / 36 * 100 for n in notes) / len(notes)
    skills["examples_evidence"] = _bound((overall + proof) / 2)
    feedback = []
    for item in result["question_feedback"]:
        if _closest(item["question"], list(_CLOCK)) is not None:
            continue
        i = _closest(item["question"], [q for q, _ in answers])
        feedback.append(item if i is None else {**item, "score": marks[i], "found": notes[i]})
    return {**result, "overall_score": overall, "category_scores": skills, "question_feedback": feedback}


def _bound(value: float) -> int:
    return int(max(0, min(100, round(value))))


def _closest(question: str, asked: list[str]) -> int | None:
    """Which question the report means. It often shortens or rewords them."""
    mine = set(words(question.lower()))
    if not mine:
        return None
    shared = [len(mine & set(words(q.lower()))) / len(mine) for q in asked]
    best = max(range(len(asked)), key=shared.__getitem__)
    return best if shared[best] >= 0.5 else None
