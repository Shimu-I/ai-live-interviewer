"""Steers the interview: what to ask about, when to dig deeper, when to move on, and how hard
to make it. The model only finds the words. A small model asked to do all of this at once
stays on one subject or jumps around, so the plan is kept here, in plain and testable code."""
import re

from app.services.focus import mix
from app.services.grounding import best_chunk
from app.services.roles import topics_for
from app.voice.turns import _ASKED, _DONT_KNOW, words

GREETING = "Say hello, give your first name, and ask one easy question about their background. Under 30 words."
STYLE = "Speak only to them, under 30 words, no recap of what they said."

SECONDS_PER_TOPIC = 150
MOST_TOPICS = 20
OPENING = "their background"


def make_plan(role: str, kind: str, seconds: int, own: list | None = None) -> list:
    """The opening topic plus as many as the time allows. `own` are the ones found in the
    resume and job description (focus.py); they take turns with the usual ones."""
    room = max(1, min(MOST_TOPICS, round((seconds - 60) / SECONDS_PER_TOPIC)))
    return [OPENING] + mix(own or [], topics_for(role, kind))[:room]


def strength_of(answer: str) -> int:
    """-1 weak, 0 fair, 1 strong. Rough on purpose: it only nudges how hard the next question is."""
    said = words(answer)
    if _DONT_KNOW.search(answer) and len(said) < 40 or len(said) < 8:
        return -1
    concrete = len(re.findall(r"\d|\b(?:because|instead|trade-?off|so that|for example|which meant|percent|compared)\b", answer, re.I))
    return 1 if len(said) >= 45 and concrete >= 2 else 0


class Director:
    def __init__(self, plan: list, done: list, difficulty: str, resume: str = "", job: str = "", own: list | None = None):
        self.left = list(plan)
        self.done = list(done)
        self.adaptive = difficulty == "ADAPTIVE"
        self.resume, self.job = resume or "", job or ""
        self.own = {t["topic"]: t for t in own or []}
        self.follow_ups = 0
        self.stuck = 0
        self.form = 0               # how the last answers went, -2 to 2
        self.basis = None           # {"source", "text"} behind the current topic

    @property
    def topic(self) -> str | None:
        return self.left[0] if self.left else None

    def _limit(self, remaining: int) -> int:
        """Follow-ups we can afford on one topic."""
        per_topic = remaining / max(1, len(self.left))
        return 1 if per_topic < 80 else 2 if per_topic < 200 else 3

    def _next_topic(self) -> str:
        if self.left:
            self.done.append(self.left.pop(0))
        self.follow_ups = self.stuck = 0
        self.basis = None
        if not self.left:
            return "Ask about something they mentioned earlier that you haven't explored."
        if mine := self.own.get(self.left[0]):
            self.basis = {"source": "resume" if mine["source"] == "resume" else "job description", "text": mine["quote"]}
        else:
            for source, text in (("resume", self.resume), ("job description", self.job)):
                if piece := best_chunk(self.left[0], text):
                    self.basis = {"source": source, "text": piece[:300]}
                    break
        note = f"Change the subject now. Ask about: {self.left[0]}."
        if self.basis and self.basis["source"] == "resume":
            note += f' Link it to this from their resume: "{self.basis["text"]}"'
        elif self.basis:
            note += f' The job needs: "{self.basis["text"]}"'
        return note

    def direct(self, answer: str, remaining: int) -> str:
        """One line of direction for the next question."""
        return f"{self._direct(answer, remaining)} {STYLE}"

    def _direct(self, answer: str, remaining: int) -> str:
        if _ASKED.search(answer) and len(words(answer)) < 25:
            return "They asked you that. Answer in one sentence, then ask your last question again in simpler words."
        strength = strength_of(answer)
        self.form = max(-2, min(2, self.form + strength)) if strength else self.form
        unsure = bool(_DONT_KNOW.search(answer)) and len(words(answer)) < 40
        self.stuck += unsure
        if self.stuck >= 2 or self.follow_ups >= self._limit(remaining):
            note = self._next_topic()
        elif unsure:
            self.follow_ups += 1
            note = "They don't know. Ask how they would go about it, or ask something simpler nearby."
        elif strength < 0:
            self.follow_ups += 1
            note = "That was thin. Ask for one concrete example."
        else:
            self.follow_ups += 1
            note = "Follow up on one specific thing they just said."
        if self.adaptive and abs(self.form) == 2:
            note += " Make it a bit harder." if self.form > 0 else " Keep it simple."
        return note
