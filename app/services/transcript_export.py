"""Builds downloadable transcripts (Markdown and plain text). Pure functions."""


def _meta_lines(meta: dict) -> list:
    return [
        ("Role", meta["role"]),
        ("Interview Type", meta["type"]),
        ("Difficulty", meta["difficulty"]),
        ("Planned Duration", f"{meta['planned_minutes']} Minutes"),
        ("Date", meta["date"]),
        ("Status", meta["status"]),
    ]


def to_markdown(meta: dict, messages) -> str:
    out = ["# AI Interview Transcript", "", "## Interview Information", ""]
    out += [f"{label}: {value}  " for label, value in _meta_lines(meta)]
    out += ["", "---", "", "## Conversation", ""]
    for speaker, text in messages:
        out += [f"### {'AI Interviewer' if speaker == 'AI' else 'Candidate'}", "", text.strip(), ""]
    out += ["---", ""]
    return "\n".join(out)


def to_text(meta: dict, messages) -> str:
    rule = "-" * 35
    out = ["AI INTERVIEW TRANSCRIPT", ""]
    out += [f"{label}: {value}" for label, value in _meta_lines(meta)]
    out += ["", rule, ""]
    for speaker, text in messages:
        out += [f"{'AI INTERVIEWER' if speaker == 'AI' else 'CANDIDATE'}:", "", text.strip(), ""]
    out += [rule, ""]
    return "\n".join(out)
