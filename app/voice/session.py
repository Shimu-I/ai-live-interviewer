"""One live interview: listens, decides whose turn it is, thinks and speaks.

The browser streams the microphone in (16 kHz mono PCM) and plays what comes back; every
decision is made here. The conversation is in one of these states:

  ready -> speaking <-> listening -> thinking -> speaking ... -> ended      (paused at any time)

What makes it feel like a person rather than a walkie-talkie:
  * The candidate just talks. We wait longer when a sentence sounds unfinished (turns.py).
  * Speech is written down during their pauses, so it is ready when they finish.
  * A short reaction plays at once while the real reply is being written.
  * Talking over the interviewer stops it; "mm-hm" doesn't.
  * If they start again just after we thought they had finished, we go back to listening.
"""
import asyncio
import base64
import logging
import random
import threading
import time
from collections import deque
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field
from datetime import timedelta

import numpy as np

from app.clock import utcnow
from app.database import SessionLocal
from app.models.interview import Interview, InterviewStatus
from app.models.interview_message import InterviewMessage, Speaker
from app.services import llm, stt
from app.services.evaluation import run_evaluation
from app.services.lifecycle import ENDED, add_message, finish_interview
from app.services.prompt_builder import build_instructions, vocabulary
from app.services.speech import interviewer, speak, speak_cached
from app.services.text_utils import pick_interrupt
from app.services.timing import is_wrap_up, remaining_seconds, time_note
from app.voice.director import GREETING, Director, make_plan
from app.voice.turns import (
    REACTIONS, drop_leading_reaction, heard_text, is_backchannel, is_empty_praise, is_off_script, last_question,
    pick_reaction, silence_needed, wants_repeat,
)
from app.voice.vad import FRAME, FRAME_SECONDS, BargeIn, SileroVad, SpeechTracker

log = logging.getLogger("uvicorn.error")

GRACE_SECONDS = 120        # how long an answer may run on after time is up
CUT_IN_FORCE_SECONDS = 6   # the wrap-up warning waits this long for a pause, then cuts in
CAPTION_EVERY = 0.9        # seconds between live-caption updates
MAX_SEGMENT_SECONDS = 24   # Whisper reads at most 30 s at once
PREROLL_FRAMES = 12        # sound kept from before speech was detected, so no first word is lost
NUDGES = [(12, "Take your time."), (30, "Would it help if I put the question another way?")]

_ears = ThreadPoolExecutor(max_workers=1, thread_name_prefix="stt")
_mouth = ThreadPoolExecutor(max_workers=1, thread_name_prefix="tts")


@dataclass
class Line:
    text: str
    wav: bytes
    seconds: float


@dataclass
class Turn:
    """What the interviewer is saying in one go."""
    id: int
    lines: list = field(default_factory=list)
    written: bool = False            # nothing more will be added
    playing: int = -1                # the line the browser is playing now
    playing_since: float = 0.0
    finished: asyncio.Event = field(default_factory=asyncio.Event)
    reaction_only: int = 0           # how many leading lines are just a reaction
    final: bool = False              # the interview ends after this turn
    cut_at: int = 0                  # where to pick up again after being cut off
    saved_id: str | None = None      # the message holding what was heard of it
    before: str = ""                 # what was already said, when this picks up an earlier turn
    kind: str = "reply"

    def position(self, now: float):
        """(line index, fraction of that line already heard)"""
        if self.playing < 0:
            return 0, 0.0
        line = self.lines[self.playing]
        return self.playing, min(1.0, (now - self.playing_since) / max(0.05, line.seconds))


class LiveInterview:
    def __init__(self, interview_id: str, send, rng=random):
        self.id = interview_id
        self._send = send
        self.rng = rng
        self.state = "ready"
        self.vad = SileroVad()
        self.tracker = SpeechTracker()
        self.barge = BargeIn()
        self.preroll = deque(maxlen=PREROLL_FRAMES)
        self.leftover = np.zeros(0, dtype=np.float32)
        self.muted = False

        self.turn: Turn | None = None
        self.turn_count = 0
        self.tasks = set()
        self.reply_task = None
        self.opening: Turn | None = None
        self.interrupted: Turn | None = None
        self.recent_reactions = deque(maxlen=4)

        self.parts = []              # finished pieces of the current answer, as text
        self.segment = []            # sound of the piece being spoken now
        self.gap = []                # sound since the last pause, needed if they carry on
        self.segment_job = None      # its transcription
        self.answer_started = None
        self.last_caption = 0.0
        self.caption_busy = False
        self.answer_message_id = None  # saved, but could still be continued
        self.ai_message_id = None
        self.directed, self.direction = 0, ""
        self.nudged = 0
        self.listening_since = 0.0

        self.wrap_given = False
        self.want_cut_in = None
        self.time_up_at = None
        self.paused_at = None
        self.timings = {}

        with SessionLocal() as db:
            interview = db.get(Interview, interview_id)
            self.duration = interview.duration
            self.started_at = interview.started_at
            self.who = interviewer(interview.interviewer)
            self.system = build_instructions(interview)
            self.words = vocabulary(interview)
            plan = interview.topics_remaining
            if not plan and not interview.topics_completed:
                plan = make_plan(interview.job_role, interview.interview_type.value, interview.duration)
            self.director = Director(
                plan or [], interview.topics_completed or [], interview.difficulty.value,
                interview.resume_text, interview.job_description, (interview.candidate_profile or {}).get("focus"),
            )
            rows = (
                db.query(InterviewMessage)
                .filter(InterviewMessage.interview_id == interview_id)
                .order_by(InterviewMessage.sequence_number)
                .all()
            )
            self.history = [
                {"role": "assistant" if m.speaker == Speaker.AI else "user", "content": m.content} for m in rows
            ]
            if interview.status == InterviewStatus.PAUSED and interview.paused_at:
                away = (utcnow() - interview.paused_at).total_seconds()
                self.paused_at = time.monotonic() - away

    # ── small helpers ──────────────────────────────────────────────────────
    async def send(self, type_: str, **data) -> None:
        await self._send({"type": type_, **data})

    async def set_state(self, state: str) -> None:
        self.state = state
        await self.send("state", state=state, remaining=self.remaining())

    def spawn(self, coroutine):
        task = asyncio.create_task(coroutine)
        self.tasks.add(task)
        task.add_done_callback(self._task_done)
        return task

    def _task_done(self, task) -> None:
        self.tasks.discard(task)
        if not task.cancelled() and task.exception():
            log.error("live interview task failed", exc_info=task.exception())

    def remaining(self) -> int:
        now = utcnow() - timedelta(seconds=time.monotonic() - self.paused_at) if self.paused_at else None
        return remaining_seconds(self.started_at, self.duration, now)

    def _heard(self, turn: Turn, skip_reaction: bool = False) -> str:
        """The part of a turn that has really been played."""
        index, fraction = turn.position(self.paused_at or time.monotonic())
        skip = turn.reaction_only if skip_reaction else 0
        if index < turn.reaction_only and skip:
            return ""
        return f"{turn.before} {heard_text([l.text for l in turn.lines[skip:]], index - skip, fraction)}".strip()

    async def _speech(self, text: str, cached: bool = False) -> Line:
        loop = asyncio.get_running_loop()
        call = (speak_cached, text, self.who.id) if cached else (speak, text, self.who)
        result = await loop.run_in_executor(_mouth, *call)
        return Line(text, result.wav, result.seconds)

    # ── before the start ───────────────────────────────────────────────────
    async def prepare(self) -> None:
        """Has the greeting written and spoken before "Begin" is clicked."""
        if self.history:
            self.spawn(llm.prime(self.system, self.history))
            await self.send("ready")
        else:
            self.opening = self._new_turn("reply")
            self.reply_task = self.spawn(self._write(self.opening, GREETING))
        for text in {t for group in REACTIONS.values() for t in group}:
            await self._speech(text, cached=True)

    async def begin(self) -> None:
        if self.state != "ready":
            return
        if self.paused_at:
            self._resume_clock()
        await self._show_topic()
        if self.opening:
            turn, self.opening = self.opening, None
            self.turn = turn
            await self.set_state("speaking" if turn.lines else "thinking")
            for i in range(len(turn.lines)):
                await self._send_line(turn, i)
            if turn.written:
                await self.send("say_end", turn=turn.id)
            self.spawn(self._finish_when_played(turn))
        elif self.history and self.history[-1]["role"] == "assistant":
            await self._listen()
        else:
            await self._reply(react=False)

    # ── speaking ───────────────────────────────────────────────────────────
    def _new_turn(self, kind: str) -> Turn:
        self.turn_count += 1
        return Turn(self.turn_count, kind=kind)

    async def _send_line(self, turn: Turn, index: int) -> None:
        line = turn.lines[index]
        await self.send(
            "say", turn=turn.id, line=index, text=line.text, seconds=round(line.seconds, 3),
            audio=base64.b64encode(line.wav).decode("ascii"),
        )

    async def _add_line(self, turn: Turn, line: Line) -> None:
        turn.lines.append(line)
        if turn is self.turn:
            if self.state == "thinking":
                await self.set_state("speaking")
            await self._send_line(turn, len(turn.lines) - 1)
        elif turn is self.opening and len(turn.lines) == 1:
            await self.send("ready")

    async def _write(self, turn: Turn, note: str | None) -> None:
        """Writes the reply and speaks it sentence by sentence. Writing doesn't wait for
        the voice: they run side by side."""
        sentences: asyncio.Queue = asyncio.Queue()
        began = time.monotonic()

        async def think():
            try:
                async for sentence in llm.stream_sentences(self.system, self.history, note, quick=True):
                    self.timings.setdefault("first_sentence", round(time.monotonic() - began, 2))
                    await sentences.put(sentence)
                    if sentence.endswith("?"):
                        break                 # one question is enough; now let them talk
                await sentences.put(None)
            except Exception as e:
                await sentences.put(e)

        thinking = self.spawn(think())
        try:
            first, praise = True, None
            while True:
                item = await sentences.get()
                if item is None:
                    break
                if isinstance(item, Exception):
                    raise item
                if first and turn.reaction_only:
                    item = drop_leading_reaction(item)
                if item and turn.kind == "reply" and turn is not self.opening and is_empty_praise(item):
                    praise, item = item, ""
                if item and is_off_script(item):
                    item = ""
                first = first and not item
                if item:
                    await self._add_line(turn, await self._speech(item))
            if len(turn.lines) <= turn.reaction_only and praise:
                await self._add_line(turn, await self._speech(praise))      # better than silence
            if len(turn.lines) <= turn.reaction_only:
                raise llm.LLMError("The model returned an empty reply.")
        except Exception as e:
            log.warning(f"reply failed: {type(e).__name__}: {e}")
            await self.send("error", detail=str(e) or type(e).__name__, retry=True)
            if turn is self.opening:
                self.opening = None
            if turn is self.turn:
                self.turn = None
                await self.set_state("stuck")
            return
        finally:
            thinking.cancel()
        turn.written = True
        if turn is self.turn:
            await self.send("say_end", turn=turn.id)

    def _save_topics(self) -> None:
        with SessionLocal() as db:
            interview = db.get(Interview, self.id)
            interview.topics_completed, interview.topics_remaining = list(self.director.done), list(self.director.left)
            db.commit()

    async def _show_topic(self) -> None:
        d = self.director
        await self.send("topic", topic=d.topic, basis=d.basis, done=len(d.done), total=len(d.done) + len(d.left))

    async def _reply(self, react: bool = True) -> None:
        """The interviewer's answer to what was just said."""
        remaining = self.remaining()
        closing = is_wrap_up(remaining, self.duration)
        answer = self.history[-1]["content"] if self.history and self.history[-1]["role"] == "user" else ""
        # Decided once per answer, so a retry or a longer version of it isn't counted twice.
        if answer and not closing and self.directed != self.answer_message_id:
            self.directed = self.answer_message_id
            self.direction = self.director.direct(answer, remaining)
            self._save_topics()
            await self._show_topic()
        note = [time_note(remaining, self.duration)]
        if answer and not closing:
            note.append(self.direction)
        turn = self._new_turn("reply")
        self.turn = turn
        self.barge.reset()
        await self.set_state("thinking")

        turn.final = closing
        self.wrap_given = self.wrap_given or closing
        reaction = pick_reaction(answer, self.recent_reactions, self.rng) if react and not closing else None
        if self.interrupted:
            note.append("They cut in while you were talking; deal with what they said.")
            self.interrupted = None
        if reaction:
            self.recent_reactions.append(reaction)
            line = await self._speech(reaction, cached=True)
            if turn is not self.turn:
                return
            turn.reaction_only = 1
            await self._add_line(turn, line)
            note.append(f'You already said "{reaction}" Go straight on.')
        self.reply_task = self.spawn(self._write(turn, " ".join(note)))
        self.spawn(self._finish_when_played(turn))

    async def _say_fixed(self, text: str, kind: str, final: bool = False) -> None:
        """A prepared phrase: the wrap-up warning, a nudge or the goodbye."""
        turn = self._new_turn(kind)
        turn.final = final
        self.turn = turn
        self.barge.reset()
        await self.set_state("speaking")
        line = await self._speech(text, cached=True)
        if turn is not self.turn:
            return
        await self._add_line(turn, line)
        turn.written = True
        await self.send("say_end", turn=turn.id)
        self.spawn(self._finish_when_played(turn))

    async def _finish_when_played(self, turn: Turn) -> None:
        """Waits for the browser to say it has played everything. If it never does (a
        background tab, say), the length of the sound decides."""
        while not turn.finished.is_set():
            if turn is not self.turn:
                return
            if turn.written:
                index, fraction = turn.position(time.monotonic())
                left = sum(l.seconds for l in turn.lines[index:]) - fraction * turn.lines[index].seconds
                try:
                    await asyncio.wait_for(turn.finished.wait(), left + 4)
                except asyncio.TimeoutError:
                    if self.state != "paused":
                        break
            else:
                await asyncio.sleep(0.1)
        if turn is not self.turn or self.state == "ended":
            return
        if turn.kind != "nudge":
            self._save_ai(" ".join([turn.before, *(l.text for l in turn.lines)]).strip())
        self.turn = None
        await self.send("said", turn=turn.id, metrics=self.timings)
        self._save_timings()
        # A question deserves an answer, even near the end.
        asked = turn.lines[-1].text.rstrip().endswith("?")
        if turn.final and (turn.kind != "reply" or not asked or self.remaining() <= 0):
            await self.end(InterviewStatus.TIME_EXPIRED if self.remaining() <= 0 else InterviewStatus.COMPLETED)
        elif self.remaining() <= 0 and turn.kind != "wrap_up":
            await self._conclude("time_up")
        else:
            await self._listen(keep_nudges=turn.kind == "nudge")

    def _save_timings(self) -> None:
        timings, self.timings = self.timings, {}
        if "first_sound" not in timings:
            return                              # nobody was waiting for this one
        with SessionLocal() as db:
            interview = db.get(Interview, self.id)
            interview.turn_metrics = [*(interview.turn_metrics or []), timings]
            db.commit()

    def _save_ai(self, text: str) -> None:
        if not text:
            return
        with SessionLocal() as db:
            self.ai_message_id = add_message(db, self.id, Speaker.AI, text).id
        self.history.append({"role": "assistant", "content": text})
        self.answer_message_id = None

    async def played(self, turn_id: int, line: int) -> None:
        """The browser started playing a line."""
        turn = self.turn
        if not turn or turn.id != turn_id or not 0 <= line < len(turn.lines):
            return
        turn.playing, turn.playing_since = line, time.monotonic()
        if self.answer_started and "first_sound" not in self.timings:
            self.timings["first_sound"] = round(time.monotonic() - self.answer_started, 2)
        if self.started_at is None:
            self.started_at = utcnow()
            with SessionLocal() as db:
                interview = db.get(Interview, self.id)
                interview.status, interview.started_at = InterviewStatus.ACTIVE, self.started_at
                db.commit()
            await self.send("started", remaining=self.remaining())

    async def played_all(self, turn_id: int) -> None:
        if self.turn and self.turn.id == turn_id and self.turn.written:
            self.turn.finished.set()

    # ── listening ──────────────────────────────────────────────────────────
    async def _listen(self, keep_nudges: bool = False) -> None:
        self.tracker.reset()
        self._drop_answer()
        self.listening_since = time.monotonic()
        if not keep_nudges:
            self.nudged = 0
        await self.set_state("listening")

    def _drop_answer(self) -> None:
        self.parts, self.segment, self.segment_job = [], [], None

    async def audio(self, data: bytes) -> None:
        samples = np.frombuffer(data[: len(data) // 2 * 2], dtype="<i2").astype(np.float32) / 32768
        self.leftover = np.concatenate([self.leftover, samples])
        while len(self.leftover) >= FRAME:
            frame, self.leftover = self.leftover[:FRAME], self.leftover[FRAME:]
            await self._frame(frame)

    async def _frame(self, frame) -> None:
        if self.muted or self.state in ("ready", "paused", "ended", "stuck"):
            return
        prob = self.vad(frame)
        self.preroll.append(frame)

        if self.state in ("speaking", "thinking"):
            if self.turn and self.turn.kind == "reply" and not self.turn.final and self.barge.feed(prob):
                await self._cut_in()
            return

        event = self.tracker.feed(prob)
        if event == "start":
            self.segment = list(self.preroll)
            self.answer_started = None
            await self.send("hearing", talking=True)
        elif event == "resume":
            await self.send("hearing", talking=True)
            await self._carry_on()
        if self.tracker.talking or event == "pause":
            if event not in ("start", "resume"):
                self.segment.append(frame)
            await self._caption()
        if event == "pause":
            await self.send("hearing", talking=False)
            self.gap = []
            self.segment_job = self.spawn(self._transcribe(list(self.segment)))
            if self.want_cut_in:
                await self._wrap_up_cut_in()
                return
        elif self.tracker.talking:
            if len(self.segment) * FRAME_SECONDS > MAX_SEGMENT_SECONDS:
                self.segment_job = self.spawn(self._transcribe(list(self.segment)))
                await self._keep_segment()
        elif self.tracker.paused:
            self.gap.append(frame)
            if not (self.segment_job and self.segment_job.done()):
                return
            text = " ".join([*self.parts, self._segment_text()]).strip()
            if self.tracker.silence >= silence_needed(text):
                await self.finish_answer()

    async def _transcribe(self, frames, fast: bool = False) -> str:
        began = time.monotonic()
        audio = np.concatenate(frames)
        text = await asyncio.get_running_loop().run_in_executor(
            _ears, stt.transcribe_samples, audio, fast, self.words
        )
        if not fast:
            self.timings["transcribe"] = round(time.monotonic() - began, 2)
        return text

    def _segment_text(self) -> str:
        job = self.segment_job
        return job.result() if job and job.done() and not job.cancelled() and not job.exception() else ""

    async def _carry_on(self) -> None:
        """Speech after a pause. Short pieces are transcribed again as one, because Whisper
        is better with context; long ones are kept as they are."""
        if len(self.segment) * FRAME_SECONDS < 10:
            self.segment_job = None
            self.segment.extend(self.gap)
            self.segment.append(self.preroll[-1])
        else:
            await self._keep_segment()
            self.segment = list(self.preroll)
        self.gap = []

    async def _keep_segment(self) -> None:
        if self.segment_job:
            text = await self.segment_job
            if text:
                self.parts.append(text)
        self.segment, self.segment_job = [], None

    async def _caption(self) -> None:
        now = time.monotonic()
        if self.caption_busy or now - self.last_caption < CAPTION_EVERY or len(self.segment) < 16:
            return
        self.caption_busy, self.last_caption = True, now
        frames, parts = list(self.segment), list(self.parts)

        async def work():
            try:
                text = await self._transcribe(frames, fast=True)
                if text and self.state == "listening":
                    await self.send("caption", text=" ".join([*parts, text]))
            finally:
                self.caption_busy, self.last_caption = False, time.monotonic()

        self.spawn(work())

    async def finish_answer(self) -> None:
        """The candidate is done (we heard the silence, or they pressed the button)."""
        if self.state != "listening":
            return
        self.answer_started = time.monotonic() - (self.tracker.silence if self.tracker.paused else 0)
        if self.segment and not self.segment_job:
            self.segment_job = self.spawn(self._transcribe(list(self.segment)))
        await self._keep_segment()
        text = " ".join(self.parts).strip()
        if self.state != "listening":
            return
        if not text:                      # a noise, not words
            await self._listen(keep_nudges=True)
            return
        await self.answer(text)

    async def answer(self, text: str) -> None:
        text = text.strip()[:6000]
        if not text or self.state not in ("listening", "speaking", "thinking", "stuck"):
            return
        if self.state in ("speaking", "thinking"):      # typed while the interviewer was busy
            await self._stop_talking()
        interrupted = self.interrupted
        if interrupted and is_backchannel(text) and await self._pick_up_again(interrupted):
            return
        if interrupted and self.reply_task:
            self.reply_task.cancel()
        self._drop_answer()
        with SessionLocal() as db:
            if self.answer_message_id and self.history and self.history[-1]["role"] == "user":
                # They carried on after we thought they had finished: same answer, longer.
                message = db.get(InterviewMessage, self.answer_message_id)
                text = f"{message.content} {text}"
                message.content = text
                db.commit()
                self.history[-1]["content"] = text
            else:
                self.answer_message_id = add_message(db, self.id, Speaker.USER, text).id
                self.history.append({"role": "user", "content": text})
        await self.send("answer", text=text)
        if self.remaining() <= 0:
            await self._conclude("closing")
        elif wants_repeat(text) and len(self.history) > 1 and self.history[-2]["role"] == "assistant":
            await self._say_fixed(f"Of course. {last_question(self.history[-2]['content'])}", "reply")
        else:
            await self._reply()

    # ── talking over each other ────────────────────────────────────────────
    async def _stop_talking(self) -> None:
        turn, self.turn = self.turn, None
        await self.send("hush", turn=turn.id)
        if turn.kind == "reply" and turn.playing >= turn.reaction_only and turn.lines:
            index, fraction = turn.position(time.monotonic())
            turn.cut_at = index + (fraction > 0.6)      # nearly said: don't repeat it
            self.interrupted = turn if fraction < 0.9 or index < len(turn.lines) - 1 else None
            if self._heard(turn, skip_reaction=True):
                self._save_ai(self._heard(turn))
                turn.saved_id = self.ai_message_id
        elif self.reply_task and turn.kind == "reply":
            # Nothing but a reaction was heard: they simply hadn't finished their answer.
            self.reply_task.cancel()
        await self._listen(keep_nudges=True)

    async def _cut_in(self) -> None:
        await self._stop_talking()
        # What they have said so far is already in the pre-roll and must count as speech.
        self.tracker.heard = self.tracker.talking = True
        self.segment = list(self.preroll)
        await self.send("hearing", talking=True)

    async def _pick_up_again(self, turn: Turn) -> bool:
        """They only said "mm-hm", so finish the thought that was cut off."""
        self.interrupted = None
        rest = turn.lines[turn.cut_at:]
        if not rest or not turn.written:
            return False
        again = self._new_turn("reply")
        again.before = " ".join(l.text for l in turn.lines[:turn.cut_at])
        if turn.saved_id:                              # replaced by the whole thing once it is said
            with SessionLocal() as db:
                db.delete(db.get(InterviewMessage, turn.saved_id))
                db.commit()
            self.history.pop()
        self.turn = again
        self._drop_answer()
        self.barge.reset()
        await self.set_state("thinking")
        for line in rest:
            await self._add_line(again, line)
        again.written = True
        await self.send("say_end", turn=again.id)
        self.spawn(self._finish_when_played(again))
        return True

    # ── the clock ──────────────────────────────────────────────────────────
    async def tick(self) -> None:
        """Called twice a second."""
        if self.started_at is None or self.state in ("ready", "paused", "ended", "stuck"):
            return
        remaining, now = self.remaining(), time.monotonic()
        answering = self.state == "listening" and self.tracker.heard

        if remaining <= 0 and self.time_up_at is None:
            self.time_up_at = now
            if answering:
                await self.send("notice", kind="time_up")
        if remaining <= 0 and self.state == "listening":
            if not answering:
                await self._conclude("time_up")
            elif now - self.time_up_at > GRACE_SECONDS:
                await self._save_so_far()
                await self._conclude("time_up")
            return
        if answering and not self.wrap_given and is_wrap_up(remaining, self.duration):
            self.wrap_given = True
            self.want_cut_in = now
        if self.want_cut_in and answering and now - self.want_cut_in > CUT_IN_FORCE_SECONDS:
            await self._wrap_up_cut_in()
        if self.state == "listening" and not self.tracker.heard and not self.muted and not self.wrap_given:
            waited = now - self.listening_since
            if self.nudged < len(NUDGES) and waited > NUDGES[self.nudged][0]:
                text = NUDGES[self.nudged][1]
                self.nudged += 1
                waited_from = self.listening_since
                await self._say_fixed(text, "nudge")
                self.listening_since = waited_from

    async def _save_so_far(self) -> None:
        if self.segment and not self.segment_job:
            self.segment_job = self.spawn(self._transcribe(list(self.segment)))
        await self._keep_segment()
        text = " ".join(self.parts).strip()
        self._drop_answer()
        if text:
            with SessionLocal() as db:
                add_message(db, self.id, Speaker.USER, text)
            self.history.append({"role": "user", "content": text})
            await self.send("answer", text=text)

    async def _wrap_up_cut_in(self) -> None:
        """Time is nearly up: politely break into a long answer."""
        self.want_cut_in = None
        await self._save_so_far()
        await self._say_fixed(pick_interrupt("wrap_up", self.rng), "wrap_up")

    async def _conclude(self, kind: str) -> None:
        await self._say_fixed(pick_interrupt(kind, self.rng), kind, final=True)

    def _resume_clock(self) -> None:
        """The clock stood still while paused, so the start moves forward by that much."""
        gap = time.monotonic() - self.paused_at
        if self.turn:
            self.turn.playing_since += gap
        self.paused_at = None
        with SessionLocal() as db:
            interview = db.get(Interview, self.id)
            interview.paused_at = None
            if self.started_at:
                self.started_at += timedelta(seconds=gap)
                interview.started_at = self.started_at
                interview.status = InterviewStatus.ACTIVE
            db.commit()

    async def pause(self) -> None:
        if self.state not in ("listening", "speaking", "thinking"):
            return
        if self.state == "listening":
            await self._save_so_far()
        self.paused_at = time.monotonic()
        with SessionLocal() as db:
            interview = db.get(Interview, self.id)
            interview.status, interview.paused_at = InterviewStatus.PAUSED, utcnow()
            db.commit()
        await self.set_state("paused")

    async def resume(self) -> None:
        if self.state != "paused":
            return
        self._resume_clock()
        if self.turn:                     # it was talking or thinking: play that turn on
            await self.set_state("speaking" if self.turn.lines else "thinking")
        elif self.history and self.history[-1]["role"] == "user":
            await self._reply()
        else:
            await self._listen()

    async def retry(self) -> None:
        if self.state == "stuck":
            await self._reply(react=False)

    async def mute(self, on: bool) -> None:
        self.muted = on
        if on and self.state == "listening" and self.tracker.heard:
            await self.finish_answer()

    # ── the end ────────────────────────────────────────────────────────────
    async def end(self, status: InterviewStatus | None = None, away: int = 0) -> None:
        if self.state == "ended":
            return
        turn, self.turn = self.turn, None
        if self.state == "listening" and (self.segment or self.parts):
            await self._save_so_far()
        self._save_cut_off(turn)
        spent = max(0, self.duration - self.remaining() - away) if self.started_at else 0
        if status is None:
            status = InterviewStatus.COMPLETED if spent >= self.duration * 0.5 else InterviewStatus.QUIT
        self.state = "ended"
        with SessionLocal() as db:
            interview = db.get(Interview, self.id)
            if interview.status in ENDED:
                status = interview.status
            elif finish_interview(db, interview, status, spent):
                threading.Thread(target=run_evaluation, args=(self.id,), daemon=True).start()
        await self.send("ended", status=status.value, seconds=max(0, int(spent)))

    def _save_cut_off(self, turn: Turn | None) -> None:
        if turn and turn.kind != "nudge" and turn.playing >= 0 and self._heard(turn, skip_reaction=True):
            self._save_ai(self._heard(turn))

    def close(self) -> None:
        """The connection is gone. Whatever was heard is kept."""
        turn, self.turn = self.turn, None
        self._save_cut_off(turn)
        for task in list(self.tasks):
            task.cancel()
