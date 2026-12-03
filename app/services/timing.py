"""
Time awareness for a live interview: when to warn the candidate that time is
nearly up, how much time is left, and the extra instruction the AI interviewer
receives so its own replies wrap up naturally. Pure functions — no I/O.
"""
from datetime import datetime


def wrap_up_seconds(duration_seconds: int) -> int:
    """Seconds before the end at which the interviewer starts wrapping up
    (15% of the interview, but never less than 20 s or more than 60 s)."""
    return int(min(60, max(20, round(duration_seconds * 0.15))))


def remaining_seconds(started_at, duration_seconds: int, now=None) -> int:
    """Seconds left, measured from when the interview actually started."""
    if started_at is None:
        return int(duration_seconds)
    now = now or datetime.utcnow()
    return max(0, int(duration_seconds - (now - started_at).total_seconds()))


def format_remaining(seconds: int) -> str:
    minutes, secs = divmod(int(seconds), 60)
    return f"{minutes} min {secs} s" if minutes else f"{secs} s"


WRAP_NOTE = (
    "TIME IS ALMOST UP (about {left} left). Do NOT start any new topic and do NOT "
    "ask a new question. In one or two short sentences, react to what the "
    "candidate just said, thank them, and close the interview warmly."
)

TIME_UP_NOTE = (
    "TIME IS UP. In one or two short sentences, say you are sorry but you are out "
    "of time, thank the candidate, and say goodbye. Do not ask any question."
)


def is_wrap_up(remaining: int, duration_seconds: int) -> bool:
    return remaining <= wrap_up_seconds(duration_seconds)


def time_note(remaining: int, duration_seconds: int) -> str:
    """Extra instruction appended to the interviewer's system prompt each turn."""
    if remaining <= 0:
        return TIME_UP_NOTE
    if is_wrap_up(remaining, duration_seconds):
        return WRAP_NOTE.format(left=format_remaining(remaining))
    return f"Time remaining in this interview: about {format_remaining(remaining)}. Pace your questions accordingly."
