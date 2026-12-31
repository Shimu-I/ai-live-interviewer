"""What a job description and a resume give an interviewer to ask about. The local model picks
the topics; each one must be backed by a line that is really in the text. No database, no network."""
import json
import re

from app.services.grounding import tokens

READ = 6000             # characters the model reads of one document
MOST = {"job": 4, "resume": 3}

PROMPTS = {
    "job": """You prepare a job interview for the role of {role}. Read the job description and pick the {most} most important skills or duties that an interviewer should ask about. Leave out benefits, salary, location, years of experience and facts about the company.""",
    "resume": """You prepare a job interview for the role of {role}. Read the candidate's resume and pick the {most} projects or achievements that are most worth asking about for this role. Leave out contact details, hobbies, schools and lists of skills.""",
}
SHAPE = """

For each one give:
- "quote": the line from the text it comes from, copied word for word, at most 25 words.
- "topic": what to ask about, in 3 to 9 plain words, starting with a small letter. Not a question.
Every topic must be about something different."""


def build_messages(kind: str, role: str, text: str) -> list[dict]:
    return [{"role": "system", "content": PROMPTS[kind].format(role=role, most=MOST[kind]) + SHAPE},
            {"role": "user", "content": text[:READ]}]


def reply_schema(kind: str) -> dict:
    item = {"quote": {"type": "string"}, "topic": {"type": "string"}}
    topics = {"type": "array", "minItems": 1, "maxItems": MOST[kind],
              "items": {"type": "object", "properties": item, "required": list(item)}}
    return {"type": "object", "properties": {"topics": topics}, "required": ["topics"]}


def read_topics(kind: str, raw: str, text: str) -> list[dict]:
    """Only topics whose quote is in the text. ValueError if the reply can't be read."""
    try:
        given = [(str(t["topic"]), str(t["quote"])) for t in json.loads(raw)["topics"]]
    except (KeyError, TypeError, json.JSONDecodeError) as e:
        raise ValueError(f"The topics couldn't be read: {e!r}")
    there, out, used = set(tokens(text)), [], []
    for topic, quote in given:
        topic = re.sub(r"\s+", " ", topic).strip(" .?\"'-")
        quote = re.sub(r"\s+", " ", quote).strip(" \"'•*-")[:240]
        words = set(tokens(quote))
        if not 3 <= len(topic) <= 90 or len(topic.split()) > 14 or not words or len(words & there) / len(words) < 0.8:
            continue
        mine = set(tokens(topic))
        if any(len(mine & u) / max(1, min(len(mine), len(u))) > 0.6 for u in used):
            continue
        used.append(mine)
        quote = _whole_line(quote, text)
        out.append({"source": kind, "topic": topic, "quote": quote})
    return out[:MOST[kind]]


def _whole_line(quote: str, text: str) -> str:
    """The model often copies half a line. The rest of it says what it was about."""
    want = set(tokens(quote))
    lines = [re.sub(r"^[\s•*\-–·]+", "", line).strip() for line in text.splitlines()]
    best = max((line for line in lines if line), key=lambda line: len(want & set(tokens(line))), default=quote)
    return best if len(best) <= 240 and want <= set(tokens(best)) else quote


def mix(own: list[dict], standard: list[str]) -> list[str]:
    """The person's own topics and the usual ones, taking turns: job, resume, usual, job ..."""
    lines = [[t["topic"] for t in own if t["source"] == "job"], [t["topic"] for t in own if t["source"] == "resume"], list(standard)]
    out = []
    while any(lines[:2]):
        out += [line.pop(0) for line in lines if line]
    return list(dict.fromkeys(out + lines[2]))
