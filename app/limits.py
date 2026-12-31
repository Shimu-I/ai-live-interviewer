"""Limits on how often things can be done, kept in memory. That is enough for one server
process, which is how this app runs; several processes would need a shared store."""
import threading
import time
from collections import deque

from fastapi import Depends, HTTPException, Request

from app.deps import get_current_user
from app.models import User


class Limit:
    """At most `times` in any `seconds`, counted per key."""

    def __init__(self, times: int, seconds: int, message: str):
        self.times, self.seconds, self.message = times, seconds, message
        self._seen: dict[str, deque] = {}
        self._lock = threading.Lock()

    def _recent(self, key: str, now: float) -> deque:
        seen = self._seen.setdefault(key, deque())
        while seen and seen[0] <= now - self.seconds:
            seen.popleft()
        return seen

    def check(self, key: str) -> None:
        now = time.monotonic()
        with self._lock:
            seen = self._recent(key, now)
            if len(seen) >= self.times:
                wait = int(seen[0] + self.seconds - now) + 1
                raise HTTPException(429, self.message, headers={"Retry-After": str(wait)})

    def count(self, key: str) -> None:
        now = time.monotonic()
        with self._lock:
            self._recent(key, now).append(now)
            if len(self._seen) > 10_000:        # forget people who haven't been around
                self._seen = {k: v for k, v in self._seen.items() if v and v[-1] > now - self.seconds}

    def forget(self, key: str) -> None:
        with self._lock:
            self._seen.pop(key, None)

    def hit(self, key: str) -> None:
        self.check(key)
        self.count(key)

    def clear(self) -> None:
        with self._lock:
            self._seen.clear()


FAILED_LOGINS = Limit(8, 15 * 60, "Too many tries. Wait 15 minutes, then log in again.")
FAILED_LOGINS_HERE = Limit(40, 15 * 60, "Too many tries. Wait 15 minutes, then log in again.")
SIGNUPS = Limit(20, 60 * 60, "Too many new accounts from here. Try again in an hour.")
AI_CALLS = Limit(40, 10 * 60, "That's a lot in a short time. Take a break for a few minutes.")
ALL = (FAILED_LOGINS, FAILED_LOGINS_HERE, SIGNUPS, AI_CALLS)


def address(request: Request) -> str:
    return request.client.host if request.client else "?"


def ai_call(user: User = Depends(get_current_user)) -> None:
    """For routes that make a model work: speech, transcripts, feedback, reports."""
    AI_CALLS.hit(user.id)
