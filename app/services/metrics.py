"""
Speaking metrics computed from the candidate's answers (their transcribed
speech). Pure functions — these numbers are shown on the report page and given
to the AI evaluator as hard facts alongside the transcript.
"""
import re

NO_SPEECH = "(no speech detected)"

_WORD = re.compile(r"[A-Za-z0-9']+")

# Filler / hedging phrases. "like" is left out on purpose: too often a real verb.
_FILLERS = {
    "um": r"\bum+\b",
    "uh": r"\buh+\b",
    "er/erm": r"\ber+m?\b",
    "you know": r"\byou know\b",
    "i mean": r"\bi mean\b",
    "basically": r"\bbasically\b",
    "actually": r"\bactually\b",
    "literally": r"\bliterally\b",
    "sort of / kind of": r"\b(?:sort|kind) of\b",
}


def is_real_answer(text) -> bool:
    t = (text or "").strip()
    return bool(t) and t != NO_SPEECH


def compute_speaking_metrics(answers) -> dict:
    real = [a.strip() for a in answers if is_real_answer(a)]
    counts = [len(_WORD.findall(a)) for a in real]
    total_words = sum(counts)

    breakdown = {}
    joined = " ".join(real).lower()
    for label, pattern in _FILLERS.items():
        hits = len(re.findall(pattern, joined))
        if hits:
            breakdown[label] = hits
    filler_total = sum(breakdown.values())

    unique_words = {w.lower() for a in real for w in _WORD.findall(a)}
    diversity = round(100 * len(unique_words) / total_words) if total_words >= 30 else None

    return {
        "answers_given": len(real),
        "skipped_answers": len(answers) - len(real),
        "total_words": total_words,
        "avg_words_per_answer": round(total_words / len(real), 1) if real else 0,
        "longest_answer_words": max(counts) if counts else 0,
        "shortest_answer_words": min(counts) if counts else 0,
        "very_short_answers": sum(1 for c in counts if c < 10),
        "filler_total": filler_total,
        "fillers_per_100_words": round(100 * filler_total / total_words, 1) if total_words else 0,
        "filler_breakdown": breakdown,
        "vocabulary_diversity": diversity,
    }
