"""
Prompt construction and output parsing for the AI interviewer's end-of-interview
evaluation. Pure functions (no database, no network) so they can be unit tested.
"""
import json
import re

CATEGORY_KEYS = ["communication", "role_knowledge", "problem_solving", "structure_clarity", "examples_evidence"]
CATEGORY_LABELS = {
    "communication": "Communication",
    "role_knowledge": "Role knowledge",
    "problem_solving": "Problem solving",
    "structure_clarity": "Structure & clarity",
    "examples_evidence": "Examples & evidence",
}

END_DESCRIPTIONS = {
    "COMPLETED": "it finished normally, nothing was cut short",
    "QUIT": "the candidate ended it early, before the planned time",
    "TIME_EXPIRED": "time ran out and the interviewer had to cut it off",
}

SYSTEM_PROMPT = """You are a senior hiring manager who has just finished a live spoken interview with a candidate for the role of {role}{level}. Write the evaluation you would put in the hiring file.

Rules:
- Judge ONLY what the candidate actually said in the transcript. Never invent answers.
- Be honest, specific and calibrated. A vague, very short, off-topic or "I don't know" answer must score low. Only correct, specific answers with concrete examples and clear structure score high. Do not inflate scores to be kind.
- Judge the content and the clarity of communication. Do not comment on accent, voice or personality, and never guess the candidate's confidence or emotions: do not use words like "confident" or "nervous".
- Only if the details say it ended early or ran out of time, judge only what was covered and say so in the summary.
- Scoring guide: 0-39 weak, 40-59 below expectations, 60-74 acceptable, 75-89 strong, 90-100 exceptional.
- Write to the candidate directly, as "you" and "your". Never write "the candidate" or "they".

Return ONLY one JSON object with exactly these keys:
{{
  "question_feedback": [{{"question": "the question that was asked", "answer_summary": "one sentence on what you said", "feedback": "what was good, what was missing, and what a stronger answer would include", "score": 55}}],
  "strengths": ["a specific strength"],
  "weaknesses": ["a specific gap or weakness"],
  "improvement_tips": ["a concrete, actionable step to improve"],
  "category_scores": {{"communication": 60, "role_knowledge": 55, "problem_solving": 48, "structure_clarity": 65, "examples_evidence": 40}},
  "summary": "You explained X clearly, and Y was a strong choice. Your answers about Z stayed general. (3-4 sentences like this, about what you really heard.)",
  "overall_score": 54
}}
Judge each answer first, then the skills, and the total last, so that it follows from the rest.
Give 2-4 strengths, 2-4 weaknesses, 3-5 improvement tips, and one question_feedback entry per main question (at most 6). The numbers above are only format examples - score the real interview."""


def format_transcript(pairs, max_chars: int = 10000) -> str:
    """pairs = [("AI"|"USER", text), ...] -> readable transcript, trimmed if huge."""
    lines = []
    for speaker, text in pairs:
        label = "Interviewer" if speaker == "AI" else "Candidate"
        lines.append(f"{label}: {text.strip()[:1200]}")
    transcript = "\n".join(lines)
    if len(transcript) > max_chars:
        head, tail = transcript[:2500], transcript[-(max_chars - 2500):]
        transcript = f"{head}\n[... middle of the conversation omitted for length ...]\n{tail}"
    return transcript


def build_eval_messages(role, level, interview_type, planned_minutes, end_status, metrics, transcript, marks=""):
    system = SYSTEM_PROMPT.format(role=role, level=f" ({level})" if level else "")
    user = (
        f"Interview details: role = {role}; type = {interview_type}; planned length = {planned_minutes} minutes; "
        f"how it ended = {END_DESCRIPTIONS.get(end_status, 'it ended')}.\n"
        f"Speaking statistics computed from the transcript: {json.dumps(metrics)}\n\n"
        f"TRANSCRIPT:\n{transcript}\n\n"
        + (f"MARKS ALREADY GIVEN for each answer. Your text must fit them:\n{marks}\n\n" if marks else "") +
        "Now write the JSON. Address the reader as \"you\" in every text."
    )
    return [{"role": "system", "content": system}, {"role": "user", "content": user}]


# ── parsing ──────────────────────────────────────────────────────────────────

def _extract_json(raw: str):
    raw = (raw or "").strip()
    try:
        return json.loads(raw)
    except json.JSONDecodeError:
        pass
    raw = re.sub(r"^```(?:json)?|```$", "", raw, flags=re.M).strip()
    start, end = raw.find("{"), raw.rfind("}")
    if start == -1 or end <= start:
        raise ValueError("The model did not return a JSON object.")
    try:
        return json.loads(raw[start:end + 1])
    except json.JSONDecodeError as e:
        raise ValueError(f"The model returned malformed JSON: {e}")


def _to_score(value):
    if isinstance(value, bool) or value is None:
        return None
    if isinstance(value, (int, float)):
        number = float(value)
    else:
        match = re.search(r"-?\d+(?:\.\d+)?", str(value))
        if not match:
            return None
        number = float(match.group())
    return int(max(0, min(100, round(number))))


def _str_list(value, limit):
    if isinstance(value, str):
        value = [value]
    if not isinstance(value, list):
        return []
    out = []
    for item in value:
        text = str(item).strip()
        if text and text.lower() not in {s.lower() for s in out}:
            out.append(text[:400])
        if len(out) >= limit:
            break
    return out


def parse_evaluation(raw: str) -> dict:
    """Turn the model's reply into a clean, bounded evaluation dict. Raises
    ValueError if the reply is unusable."""
    data = _extract_json(raw)
    if not isinstance(data, dict):
        raise ValueError("The model did not return a JSON object.")

    given = data.get("category_scores") if isinstance(data.get("category_scores"), dict) else {}
    scores = {key: _to_score(given.get(key)) for key in CATEGORY_KEYS}
    available = [v for v in scores.values() if v is not None]

    overall = _to_score(data.get("overall_score"))
    if overall is None:
        if not available:
            raise ValueError("The model gave no scores.")
        overall = round(sum(available) / len(available))
    for key, value in scores.items():
        if value is None:
            scores[key] = overall

    feedback = []
    raw_feedback = data.get("question_feedback")
    for item in raw_feedback[:8] if isinstance(raw_feedback, list) else []:
        if not isinstance(item, dict):
            continue
        feedback.append({
            "question": str(item.get("question", "")).strip()[:300],
            "answer_summary": str(item.get("answer_summary", "")).strip()[:400],
            "feedback": str(item.get("feedback", "")).strip()[:700],
            "score": _to_score(item.get("score")),
        })

    return {
        "overall_score": overall,
        "category_scores": scores,
        "summary": str(data.get("summary") or "").strip()[:1500],
        "strengths": _str_list(data.get("strengths"), 5),
        "weaknesses": _str_list(data.get("weaknesses"), 5),
        "improvement_tips": _str_list(data.get("improvement_tips"), 6),
        "question_feedback": feedback,
    }
