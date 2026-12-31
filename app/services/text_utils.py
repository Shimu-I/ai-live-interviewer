"""
Text helpers for streaming speech: clean LLM output so it reads and sounds
natural, split a growing text buffer into speakable sentences, and the fixed
phrases the interviewer uses when it has to interrupt. Pure functions.
"""
import random
import re

_ABBREVIATIONS = {"e.g", "i.e", "mr", "mrs", "ms", "dr", "vs", "etc", "st", "jr", "sr", "prof"}


def clean_for_speech(text: str) -> str:
    """Strip markdown, stage directions like *smiles*, speaker labels and list
    markers so the text can be shown and spoken as-is."""
    text = re.sub(r"\*\*([^*]+)\*\*", r"\1", text)      # **bold** -> bold
    text = re.sub(r"\*[^*\n]{1,40}\*", "", text)        # *smiles* -> removed
    text = re.sub(r"[*_`#>]+", "", text)
    text = re.sub(r"^\s*(interviewer|ai|assistant)\s*:\s*", "", text, flags=re.I)
    text = re.sub(r"^\s*(?:[-•]|\d+[.)])\s+", "", text)
    text = re.sub(r"\s+", " ", text).strip()
    # Small models like to put their whole line in quotes; streamed, only one end shows.
    if text.count('"') == 1:
        text = text.replace('"', "")
    elif len(text) > 2 and text[0] == text[-1] == '"' and text.count('"') == 2:
        text = text[1:-1]
    return text.strip()


def _is_abbreviation(segment: str) -> bool:
    match = re.search(r"([A-Za-z]+(?:\.[A-Za-z]+)*)$", segment)
    return bool(match) and match.group(1).lower() in _ABBREVIATIONS


def pop_sentences(buffer: str, final: bool = False, min_len: int = 18):
    """
    Split `buffer` into complete sentences, returning (sentences, remainder).
    A sentence ends at . ! ? followed by whitespace (or at a line break). Very
    short pieces ("Hello!") are merged into the next sentence so the voice
    doesn't speak tiny fragments. With final=True the remainder is flushed too.
    """
    sentences = []
    start = 0
    i = 0
    n = len(buffer)

    while i < n:
        ch = buffer[i]
        end = None
        if ch in ".!?":
            j = i + 1
            while j < n and buffer[j] in ".!?\"')]":
                j += 1
            if j < n and buffer[j].isspace() and not (ch == "." and _is_abbreviation(buffer[start:i])):
                end = j
            i = j
        elif ch == "\n":
            end = i
            i += 1
        else:
            i += 1
            continue

        if end is None:
            continue
        candidate = clean_for_speech(buffer[start:end])
        if not candidate:
            start = end
        elif len(candidate) >= min_len:
            sentences.append(candidate)
            start = end

    remainder = buffer[start:]
    if final:
        tail = clean_for_speech(remainder)
        if tail:
            sentences.append(tail)
        remainder = ""
    return sentences, remainder


def pop_first_clause(buffer: str, min_len: int = 22):
    """The opening clause of a reply ("On the churn model,"), so the voice can start before
    the whole sentence is written. Returns (clause, rest), or (None, buffer) if not yet."""
    match = re.search(r"[,;:](?=\s)", buffer[min_len:])
    if not match:
        return None, buffer
    end = min_len + match.end()
    clause = clean_for_speech(buffer[:end])
    return (clause, buffer[end:]) if len(clause) >= min_len else (None, buffer)


INTERRUPT_TEXTS = {
    "wrap_up": [
        "Sorry to interrupt, but we're running short on time, so let's start wrapping up. Please finish your last point.",
        "I'll jump in here, because we're almost out of time. Let's wrap up. Go ahead and finish your thought.",
        "Excuse me for cutting in. We only have a little time left, so please bring your answer to a close.",
    ],
    # Time is up and the candidate has just finished their answer: thank them and conclude.
    "closing": [
        "Thank you, that was helpful. We're out of time now, so I'll wrap up here. Thanks so much for speaking with me today, and best of luck.",
        "Thanks for finishing that thought. That's all the time we have, so let's conclude here. It was a pleasure talking with you, and good luck.",
    ],
    # Time is up and nothing was in progress (or the candidate kept going far too long).
    "time_up": [
        "I'm sorry, but we're out of time and can't go any longer. Thank you so much for your time today. It was a pleasure speaking with you.",
        "I'm sorry to stop you there, but our time is up and we can't continue any further. Thank you for the conversation, and best of luck.",
    ],
}


def pick_interrupt(kind: str, rng=random) -> str:
    return rng.choice(INTERRUPT_TEXTS[kind])


def slugify(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-") or "interview"
