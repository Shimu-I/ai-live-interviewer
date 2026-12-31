"""Judgement calls a human interviewer makes without thinking: has this person finished,
was that an interruption or just "mm-hm", and how do I react? Pure functions."""
import re

# Ending on one of these means there is more to come.
_UNFINISHED = {
    "and", "but", "so", "because", "or", "then", "that", "which", "the", "a", "an", "to", "of", "with",
    "for", "in", "on", "at", "from", "is", "was", "were", "are", "i", "we", "my", "our", "like", "um",
    "uh", "er", "erm", "well", "if", "when", "as", "by", "also", "basically", "actually",
}
_BACKCHANNEL = {
    "yeah", "yes", "yep", "ok", "okay", "right", "sure", "mm", "mhm", "hmm", "hm", "uh", "huh", "uhhuh",
    "mmhmm", "i", "see", "got", "it", "alright", "cool", "great", "thanks", "thank", "you",
}


def words(text: str) -> list:
    return re.findall(r"[a-z0-9']+", (text or "").lower().replace("-", ""))


def silence_needed(text: str) -> float:
    """Seconds of silence after which we take the answer as finished. People pause to
    think, so an unfinished sentence earns more patience than a finished one."""
    stripped = (text or "").strip()
    said = words(stripped)
    if not said:
        return 1.4
    if said[-1] in _UNFINISHED or stripped.endswith((",", "...", "…", "-", "–", ":")):
        return 2.6
    if stripped[-1] not in ".!?":
        return 1.8
    return 1.0 if len(said) <= 3 else 1.25


def is_backchannel(text: str) -> bool:
    """"Mm-hm", "yeah", "okay": the listener nodding along, not taking the turn."""
    said = words(text)
    return 0 < len(said) <= 4 and all(w in _BACKCHANNEL for w in said)


_DONT_KNOW = re.compile(r"\b(don'?t|do not|not) (really |quite )?(know|sure|remember)\b|\bno idea\b", re.I)
_ASKED = re.compile(r"\?\s*$|\b(repeat|rephrase|say that again|what do you mean)\b", re.I)

REACTIONS = {
    "short": ["Okay.", "Alright.", "Mm-hm.", "Right."],
    "long": ["Okay, got it.", "Right, okay.", "Mm, I see.", "Got it, thanks.", "Alright, that makes sense.", "Okay, that helps.",
             "Okay. Let me pick up on one thing there.", "Right. I'd like to dig into that a little."],
    "unsure": ["That's fine.", "No problem.", "That's okay."],
    "asked": ["Sure.", "Yeah, of course."],
}


def pick_reaction(answer: str, recent, rng) -> str | None:
    """A few words said at once, while the real reply is still being thought up. Never the
    same as the last few, and sometimes nothing, because people don't always react."""
    if _ASKED.search(answer or ""):
        kind = "asked"
    elif _DONT_KNOW.search(answer or ""):
        kind = "unsure"
    else:
        kind = "short" if len(words(answer)) < 12 else "long"
        if rng.random() < 0.15:
            return None
    fresh = [r for r in REACTIONS[kind] if r not in list(recent)[-3:]]
    return rng.choice(fresh or REACTIONS[kind])


_LEADING_ACK = re.compile(
    r"^(?:(?:oh|ah|okay|ok|alright|all right|right|great|good|nice|excellent|amazing|awesome|wonderful|fantastic|perfect|"
    r"got it|i see|sure|of course|no problem|that'?s (?:great|good|fine|okay|interesting|awesome|fantastic|wonderful|excellent)|"
    r"interesting|thanks|thank you|thanks for sharing(?: that)?|thank you for sharing(?: that)?|makes sense|that makes sense)"
    r"\s*(?:[,.!]|[-–—]\s)\s*)+",
    re.I,
)


def drop_leading_reaction(sentence: str) -> str:
    """The reaction was already spoken, so "Great! So what..." becomes "So what..."."""
    rest = _LEADING_ACK.sub("", sentence).strip()
    return rest[0].upper() + rest[1:] if rest else ""


_PRAISE = re.compile(
    r"\b(?:that|this|it|which|what)(?:'?s| is| was| sounds?|)\s+(?:like\s+)?(?:an?\s+)?(?:really |very |quite |pretty |truly |such an? )?"
    r"(?:great|good|impressive|excellent|fantastic|awesome|amazing|solid|wonderful|interesting|smart|nice)\b"
    r"|\b(?:good|great|nice|excellent) (?:job|point|question|answer|choice|approach|work)\b",
    re.I,
)


def is_empty_praise(sentence: str) -> bool:
    """"That's a great approach." A real interviewer rarely grades each answer, and small
    models do it constantly however they are asked not to."""
    return "?" not in sentence and len(sentence.split()) <= 14 and bool(_PRAISE.search(sentence))


_REPEAT = re.compile(
    r"\b(repeat (?:that|the question|it|this)|say (?:that|it) (?:again|once more)|didn'?t (?:quite )?(?:catch|hear)|"
    r"come again|what was the question|pardon)\b", re.I)


def wants_repeat(answer: str) -> bool:
    return len(words(answer)) <= 14 and bool(_REPEAT.search(answer or ""))


def last_question(text: str) -> str:
    """The question at the end of a turn, to be asked again word for word."""
    parts = re.split(r"(?<=[.!?…])\s+", (text or "").strip())
    questions = [p for p in parts if p.endswith("?")]
    return questions[-1] if questions else (parts[-1] if parts else "")


_OFF_SCRIPT = re.compile(r"\b(the candidate|producer|your note|as an ai|language model|these instructions)\b", re.I)


def is_off_script(sentence: str) -> bool:
    """The model talking about its instructions instead of to the person."""
    return bool(_OFF_SCRIPT.search(sentence))


def heard_text(sentences, index: int, fraction: float) -> str:
    """What was really said out loud before the candidate cut in."""
    full = list(sentences[:index])
    if index < len(sentences):
        part = sentences[index].split()
        n = int(len(part) * max(0.0, min(1.0, fraction)))
        if n >= len(part):
            full.append(sentences[index])
        elif n >= 2:
            full.append(" ".join(part[:n]).rstrip(",.;:") + "…")
    return " ".join(full).strip()
