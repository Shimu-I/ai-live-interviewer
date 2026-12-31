"""Turns written text into text that sounds right when read aloud. The screen keeps the
written form; only the voice gets this one. Pure functions."""
import re

_SPOKEN = [
    (r"\bC\+\+", "C plus plus"), (r"\bC#", "C sharp"), (r"\bF#", "F sharp"), (r"\.NET\b", "dot net"),
    (r"\bNode\.js\b", "Node J S"), (r"\bNext\.js\b", "Next J S"), (r"\bVue\.js\b", "Vue J S"),
    (r"\bCI/CD\b", "C I, C D"), (r"\bA/B\b", "A B"), (r"\bI/O\b", "I O"), (r"\bTCP/IP\b", "T C P I P"),
    (r"\bMySQL\b", "My sequel"), (r"\bPostgreSQL\b", "Postgres"), (r"\bNoSQL\b", "no sequel"), (r"\bSQL\b", "sequel"),
    (r"\bRAG\b", "rag"), (r"\bLLMs\b", "L L M's"), (r"\bLoRA\b", "Laura"), (r"\bOAuth\b", "oh auth"),
    (r"\bkubectl\b", "kube control"), (r"\bK8s\b", "Kubernetes"), (r"\bnginx\b", "engine X"),
    (r"\be\.g\.,?", "for example,"), (r"\bi\.e\.,?", "that is,"), (r"\betc\.", "and so on."), (r"\bvs\.?\s", "versus "),
    (r"(\d)\s*%", r"\1 percent"), (r"\s&\s", " and "), (r"(\d)x\b", r"\1 times"),
    (r"\b(\w+)/(\w+)\b", r"\1 or \2"),
]


def spoken(text: str) -> str:
    for pattern, replacement in _SPOKEN:
        text = re.sub(pattern, replacement, text)
    text = re.sub(r"\s*[–—]\s*|\s+-\s+", ", ", text)
    text = re.sub(r"[\"“”()\[\]]", "", text)
    return re.sub(r"\s+", " ", text).strip()


def pause_after(text: str) -> float:
    """Seconds of quiet after a sentence. A real speaker breathes between thoughts."""
    end = text.rstrip()[-1:]
    if end in ",;:":
        return 0.04              # the sentence goes on in the next line
    if len(text.split()) <= 4:
        return 0.28              # a short reaction, then a beat before the question
    return {"?": 0.1, "!": 0.2}.get(end, 0.26)
