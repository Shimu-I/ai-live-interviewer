"""Finds the part of a resume or job description that fits a topic, so a question can be
about something the candidate really did. Word matching (BM25), no extra model needed."""
import math
import re
from collections import Counter

_STOP = set(
    "a an and are as at be been by for from had has have how i in into is it its my of on or our that the their they this to "
    "was we were what when where which who will with you your not one them than then there using used use work worked working "
    "a's about would dealing choosing real make making something".split()
)
_ALSO = {
    "production": "deployed deploy serving docker kubernetes api released launched", "deployment": "deployed deploy docker kubernetes",
    "metric": "accuracy recall precision auc f1", "validating": "validation accuracy recall precision auc f1 cross",
    "retrieval": "rag search embeddings vector index", "embedding": "embeddings vector rag", "imbalanced": "imbalance fraud churn recall",
    "monitoring": "monitor alerts grafana prometheus drift", "team": "led team colleagues mentored", "lead": "led managed owned mentored",
    "database": "sql postgresql mysql mongodb", "fine": "tuned lora", "faster": "latency speed optimised optimized performance",
    "pressure": "deadline", "messy": "cleaning cleaned missing pipeline", "experiment": "test hypothesis experiments",
}


def tokens(text: str) -> list:
    out = []
    for word in re.findall(r"[a-z0-9+#]+", text.lower()):
        if len(word) > 1 and word not in _STOP:
            out.append(word[:-1] if len(word) > 4 and word.endswith("s") and not word.endswith("ss") else word)
    return out


def chunks(text: str, size: int = 260) -> list:
    """Lines and bullet points, joined up to about `size` characters."""
    out, current = [], ""
    for line in re.split(r"\n+|(?<=[.!?])\s+(?=[A-Z])", text or ""):
        line = re.sub(r"^[\s•*\-–·]+", "", line).strip()
        if not line:
            continue
        if current and len(current) + len(line) > size:
            out.append(current)
            current = ""
        current = f"{current} {line}".strip()[:600]
    return out + [current] if current else out


def best_chunk(topic: str, text: str, minimum: float = 1.2):
    """The piece of text that fits the topic best, or None when nothing really does."""
    pieces = chunks(text)
    if not pieces:
        return None
    query = tokens(topic)
    query += [w for q in query for w in tokens(_ALSO.get(q, ""))]
    bags = [Counter(tokens(p)) for p in pieces]
    average = sum(sum(b.values()) for b in bags) / len(bags) or 1
    seen_in = Counter(w for b in bags for w in b)

    def score(bag):
        length = sum(bag.values())
        total = 0.0
        for word in set(query):
            if n := bag[word]:
                rarity = math.log(1 + (len(bags) - seen_in[word] + 0.5) / (seen_in[word] + 0.5)) + 0.5
                total += rarity * n * 2.2 / (n + 1.2 * (0.25 + 0.75 * length / average))
        return total

    scored = [(score(b), i) for i, b in enumerate(bags)]
    top, index = max(scored, key=lambda s: (s[0], -s[1]))
    return pieces[index] if top >= minimum else None
