"""One place for "now". Times are stored as naive UTC, as every existing row already is."""
from datetime import datetime, timezone


def utcnow() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)
