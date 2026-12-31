"""How to approach a question: a flow to follow, not an answer to learn by heart.

The kind of question decides the flow, and that is settled here, so it is always a sound one.
The local model only adds a few cues to each step: short things to think of for this one
question. Whole sentences from a model this small were vague or an answer to recite, so
those are not used. No database, no network."""
import json
import re
from typing import NamedTuple

from app.services.grounding import tokens

BATCH = 1               # questions per call; with two, both often got the same cues
MOST_WORDS = 7          # in one cue


class Step(NamedTuple):
    title: str
    hint: str
    shows: str | None       # which fact about an answer (marking.py) this step provides


class Flow(NamedTuple):
    name: str
    looks_for: str
    steps: tuple
    avoid: str


FLOWS = {
    "story": Flow("Tell it as a short story", "What you did yourself, and what came of it.", (
        Step("Set the scene", "One sentence: where it was, and what the problem was.", "answered"),
        Step("Say what you did", "Your own part, step by step. Name the tools and people involved.", "detail"),
        Step("Explain your choice", "Why you did it that way and not another way.", "reason"),
        Step("End with the result", "What changed, with a number or a clear before and after.", "result")),
        "Saying \"we\" all the time, so nobody can tell what your part was."),
    "approach": Flow("Think out loud, in order", "How you go about a problem, not whether you know one right answer.", (
        Step("Start with the goal", "Say what a good outcome is, and what you would find out first.", "answered"),
        Step("Walk through your steps", "Two to four steps, in the order you would do them.", "detail"),
        Step("Say why", "What makes this a better way than the obvious alternative.", "reason"),
        Step("Say how you'd check it", "What you would measure, and what would make you change course.", "result")),
        "Jumping to a tool before saying what you want to achieve."),
    "choice": Flow("Make a choice and defend it", "Whether you can weigh options against each other.", (
        Step("Name your choice", "Say it first, in one sentence.", "answered"),
        Step("Name the alternative", "What else you could have used, and how they differ in practice.", "detail"),
        Step("Give the deciding reason", "The one thing about the situation that settled it.", "reason"),
        Step("Say what it led to", "What you gained, what it cost, and when you would choose differently.", "result")),
        "Saying that it depends, without saying on what."),
    "concept": Flow("Explain it, then make it real", "Whether you understand it well enough to use it.", (
        Step("Say it simply", "One sentence that a colleague from another team would understand.", "answered"),
        Step("Give an example", "A real case where you used it or met it.", "detail"),
        Step("Say why it matters", "What goes wrong without it.", "reason"),
        Step("Name its limit", "How you can tell it worked, and when it is the wrong thing to use.", "result")),
        "Reciting a definition and stopping there."),
    "you": Flow("Answer, then prove it", "What drives you, and whether it fits this job.", (
        Step("Give the short answer", "One clear sentence, before any background.", "answered"),
        Step("Back it up", "One moment from your work or studies that shows it.", "detail"),
        Step("Link it to this job", "Why that matters for the work you would do here.", "reason"),
        Step("Finish on what came of it", "What you achieved or learned, as concretely as you can.", "result")),
        "Listing nice words about yourself without an example."),
}

_ABOUT_YOU = re.compile(
    r"\b(about yourself|your background|background|strengths?|weakness(es)?|motivat\w+|salary|career|brings? you|interests? you|drew you|"
    r"five years|describe you|working on (at the moment|right now|these days|currently)|currently working|why (do|did|would|are) you (want|apply|appl\w+|interested|leav\w+))\b", re.I)
_CHOICE = re.compile(r"\b(why (did|do|would) you (choose|chose|pick|use|go|decide|opt)|instead of|rather than|versus|vs|trade-?offs?|prefer|choose between|decide between|which (one|of))\b", re.I)
_STORY = re.compile(
    r"\b(tell me about|walk me through|describe|give me an example|share an example|example of|a time|can you recall|"
    r"what (happened|went wrong)|how did|what did|did you|have you|was your|were you|what was|what were)\b", re.I)
_APPROACH = re.compile(r"\b(how (would|do|can|might|should|could) you|what would|how will you|where would|imagine|suppose|if you|what steps|approach)\b", re.I)
_CONCEPT = re.compile(r"\b(what('s| is| are| does)|explain|define|difference between|how (does|do|is|are)|why (is|are|does|do))\b", re.I)


def kind_of(question: str) -> str:
    """Which flow fits. Looks at the last thing asked, because a reply may start with a remark."""
    asked = [p for p in re.split(r"(?<=[.!?])\s+", question.strip()) if p]
    asked = next((p for p in reversed(asked) if p.endswith("?")), asked[-1] if asked else "")
    for kind, pattern in (("you", _ABOUT_YOU), ("choice", _CHOICE), ("approach", _APPROACH), ("story", _STORY), ("concept", _CONCEPT)):
        if pattern.search(asked):
            return kind
    return "approach"


def plain(question: str) -> dict:
    """The flow without the model. Always works, also for reports from before this existed."""
    kind = kind_of(question)
    flow = FLOWS[kind]
    return {"kind": kind, "name": flow.name, "looks_for": flow.looks_for, "avoid": flow.avoid,
            "steps": [{"title": s.title, "hint": s.hint, "shows": s.shows, "cues": []} for s in flow.steps]}


PROMPT = """You help someone prepare for a job interview for the role of {role}. For every numbered question you get four steps of a good answer. For each step, give 2 or 3 cues: concrete things from the subject of THIS question that could be mentioned there. They jog the memory; they are not the answer. They must fit the work this person talked about; never bring in another project or field.

A cue is 2 to 6 words, no sentence. Never use "I", "my", "we" or "you". No numbers that nobody gave you.

Example. They talked about: Organising a school trip to the mountains.
Question: How did you make sure it went well?
"step1": ["forty pupils", "bad weather forecast"]
"step2": ["a list of risks", "calling the hostel", "a plan for rain"]
"step3": ["safety before fun", "no second chance"]
"step4": ["everyone back on time", "what the parents said"]

Do the same for each question below, about its own subject."""


def build_messages(role: str, questions: list[str], said: str = "") -> list[dict]:
    """`said` is what the person talked about, so that "it" in a question means something."""
    listed = [f"They talked about: {said[:900]}"] if said else []
    for i, q in enumerate(questions, 1):
        steps = "\n".join(f"step{n}: {s.title}. {s.hint}" for n, s in enumerate(FLOWS[kind_of(q)].steps, 1))
        listed.append(f"{i}. Question: {q[:300]}\n{steps}")
    return [{"role": "system", "content": PROMPT.format(role=role)}, {"role": "user", "content": "\n\n".join(listed)}]


EXAMPLE = {cue for line in re.findall(r'^"step\d": \[(.+)\]$', PROMPT, re.M) for cue in re.findall(r'"([^"]+)"', line)}
STEPS = ("step1", "step2", "step3", "step4")


def reply_schema(count: int) -> dict:
    cues = {"type": "array", "minItems": 2, "maxItems": 3, "items": {"type": "string"}}
    plans = {"type": "array", "minItems": count, "maxItems": count,
             "items": {"type": "object", "properties": {key: cues for key in STEPS}, "required": list(STEPS)}}
    return {"type": "object", "properties": {"plans": plans}, "required": ["plans"]}


_A_SENTENCE = re.compile(r"\b(I|I'(m|ve|d|ll)|my|we|we'(re|ve|d)|our|you|your)\b|\d|[.!?:]\s", re.I)


def _cue(text) -> str | None:
    """A cue, tidied, or None if it is a sentence, has a made-up number, or was in the example."""
    text = " ".join(str(text or "").split()).strip("\"'-•. ")
    if not 1 <= len(text.split()) <= MOST_WORDS or not 3 <= len(text) <= 60 or _A_SENTENCE.search(text) or text.lower() in EXAMPLE:
        return None
    return text


def read_plans(raw: str, questions: list[str]) -> list[dict]:
    """The model's cues put into the flows. Without usable ones a step keeps only its own text."""
    plans = [plain(q) for q in questions]
    try:
        for plan, given in zip(plans, json.loads(raw)["plans"]):
            seen = []
            for step, key in zip(plan["steps"], STEPS):
                own = set(tokens(f"{step['title']} {step['hint']}"))
                for text in given[key]:
                    cue = _cue(text)
                    mine = set(tokens(cue or ""))
                    if mine and not mine <= own and mine not in seen:
                        seen.append(mine)
                        step["cues"].append(cue)
    except (KeyError, TypeError, AttributeError, json.JSONDecodeError):
        pass
    return plans


def add(role: str, feedback: list[dict], ask) -> list[dict]:
    """Gives every question in a report its strategy. `ask(messages, schema, most_words)` calls the model."""
    out = []
    said = " ".join(f.get("answer_summary") or "" for f in feedback).strip()
    for i in range(0, len(feedback), BATCH):
        batch = feedback[i:i + BATCH]
        questions = [f["question"] for f in batch]
        plans = read_plans(ask(build_messages(role, questions, said), reply_schema(len(batch)), 160 * len(batch)), questions)
        out += [{**f, "strategy": p} for f, p in zip(batch, plans)]
    return out
