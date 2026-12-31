"""Holds a real spoken interview with a running server: a synthetic candidate talks in real
time through the same connection the browser uses. Needs Ollama and the voice files, so it is
run by hand, not in CI.

    python tests/live/talk.py http://localhost:8000 answer
    python tests/live/talk.py http://localhost:8000 interrupt
"""
import asyncio
import base64
import json
import sys
import time
import uuid
from pathlib import Path

import httpx
import numpy as np
import websockets

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from app.services.speech import Interviewer, speak  # noqa: E402

CANDIDATE = Interviewer("candidate", "Sam", "", "am_fenrir")
STEP = 1024                                       # 64 ms of sound per message


def sound(text: str, quiet: float = 0.0):
    wav = speak(text, CANDIDATE).wav
    x = np.frombuffer(wav[44:], dtype="<i2").astype(np.float32)
    n = int(len(x) * 16000 / 24000)
    y = np.interp(np.linspace(0, len(x) - 1, n), np.arange(len(x)), x)
    return np.concatenate([y, np.zeros(int(16000 * quiet))])


class Candidate:
    def __init__(self, ws):
        self.ws, self.queue, self.start = ws, [], time.monotonic()
        self.state, self.turn, self.lines, self.last_line, self.ends_at = None, None, [], 0, 0
        self.written, self.ready, self.ended = False, asyncio.Event(), asyncio.Event()
        self.spoke_until, self.first_sound_after, self.events = None, [], []

    def log(self, *a):
        print(f"{time.monotonic() - self.start:6.1f}s", *a, flush=True)

    async def microphone(self):
        rng, due = np.random.default_rng(1), time.monotonic()
        while not self.ended.is_set():
            chunk = rng.normal(0, 12, STEP)         # quiet room noise
            if self.queue:
                part, self.queue = self.queue[:STEP], self.queue[STEP:]
                chunk[: len(part)] += part
                if not len(self.queue):
                    self.spoke_until = time.monotonic()
            await self.ws.send(chunk.clip(-32768, 32767).astype("<i2").tobytes())
            due += STEP / 16000
            await asyncio.sleep(max(0, due - time.monotonic()))

    def talk(self, audio):
        self.queue = list(audio) if not len(self.queue) else self.queue + list(audio)

    async def speaker(self):
        """Plays lines one after another, on a clock, and reports it like the browser does."""
        while not self.ended.is_set():
            if self.lines:
                turn, line, seconds = self.lines.pop(0)
                self.busy = True
                await self.ws.send(json.dumps({"type": "playing", "turn": turn, "line": line}))
                if self.spoke_until:
                    self.first_sound_after.append(round(time.monotonic() - self.spoke_until, 2))
                    self.log(f"   first sound {self.first_sound_after[-1]} s after the candidate stopped")
                    self.spoke_until = None
                end = time.monotonic() + seconds
                while time.monotonic() < end and self.turn == turn:
                    await asyncio.sleep(0.02)
                self.busy = False
            elif self.written and self.turn:
                turn, self.written = self.turn, False
                await self.ws.send(json.dumps({"type": "played", "turn": turn}))
            await asyncio.sleep(0.02)

    async def reader(self):
        try:
            async for raw in self.ws:
                m = json.loads(raw)
                self.events.append(m)
                if m["type"] == "ready":
                    self.ready.set()
                elif m["type"] == "state":
                    self.state = m["state"]
                    self.log(f"[{self.state}]")
                elif m["type"] == "say":
                    self.turn = m["turn"]
                    self.lines.append((m["turn"], m["line"], m["seconds"]))
                    self.log("AI:", m["text"], f"({m['seconds']} s, {len(base64.b64decode(m['audio'])) // 1000} kB)")
                elif m["type"] == "say_end":
                    self.written = True
                elif m["type"] == "hush":
                    self.turn, self.lines, self.written = None, [], False
                    self.log("-- interviewer stops --")
                elif m["type"] in ("caption", "answer", "error", "notice", "said", "ended"):
                    self.log(m["type"] + ":", m.get("text") or m.get("detail") or m.get("metrics") or m.get("status") or m.get("kind"))
                if m["type"] == "ended":
                    break
        except websockets.ConnectionClosed as e:
            self.log("closed", e)
        self.ended.set()

    async def until(self, state, limit=45):
        end = time.monotonic() + limit
        while self.state != state and not self.ended.is_set():
            if time.monotonic() > end:
                raise TimeoutError(f"still {self.state}, wanted {state}")
            await asyncio.sleep(0.02)


async def main(base: str, scene: str) -> None:
    async with httpx.AsyncClient(base_url=base) as http:
        await http.post("/signup", data={"email": f"t{uuid.uuid4().hex[:8]}@test.io", "password": "secret123", "full_name": "Sam"})
        r = await http.post("/interviews", data={"job_role": "Machine Learning Engineer", "experience_level": "Junior", "duration_minutes": "5"})
        iid = r.headers["location"].split("/")[2]
        cookie = http.cookies["session_token"]
    answer = np.concatenate([sound("Hi. So, my last project was a churn model for a telecom company, and", 0.9),
                             sound("I trained it with X G Boost, and got recall up to eighty percent.")])
    mmhm, cut = sound("Okay."), sound("Sorry, could I just ask, do you mean the churn project, or something else?")
    async with websockets.connect(base.replace("http", "ws") + f"/ws/interviews/{iid}",
                                  additional_headers={"Cookie": f"session_token={cookie}"}, max_size=2**24) as ws:
        c = Candidate(ws)
        jobs = [asyncio.create_task(j()) for j in (c.reader, c.microphone, c.speaker)]
        await c.ready.wait()
        c.log("greeting is ready")
        await ws.send('{"type": "begin"}')
        await c.until("speaking")
        if scene == "interrupt":
            await asyncio.sleep(1.5)
            c.log("candidate says okay")
            c.talk(mmhm)
            await asyncio.sleep(6)
            await c.until("speaking")
            await asyncio.sleep(1)
            c.log("candidate cuts in")
            c.talk(cut)
        else:
            await c.until("listening")
            await asyncio.sleep(0.7)
            c.talk(answer)
        await c.until("listening")
        await c.until("speaking")
        await c.until("listening")
        await ws.send('{"type": "end"}')
        await asyncio.wait_for(c.ended.wait(), 10)
        for j in jobs:
            j.cancel()
        print("first sound after each answer:", c.first_sound_after)


if __name__ == "__main__":
    asyncio.run(main(*(sys.argv[1:] + ["http://localhost:8000", "answer"][len(sys.argv) - 1:])))
