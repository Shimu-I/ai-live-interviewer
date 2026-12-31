"""The live conversation over its real WebSocket, database and turn-taking code. Only the
models are stand-ins: loud sound counts as speech, and transcripts and replies are canned."""
import json
import time
import unittest
import uuid
from unittest import mock

import numpy as np
from starlette.websockets import WebSocketDisconnect

from tests.api.support import REPORT, V1, new_client, sign_up  # sets the test database first

from app.database import SessionLocal
from app.models import Interview, InterviewMessage
from app.services import llm
from app.services.speech import Speech
from app.voice.session import LiveInterview

LOUD = (np.ones(1024, dtype="<i2") * 8000).tobytes()       # 64 ms
QUIET = bytes(2048)


class FakeVad:
    def __call__(self, frame):
        return 0.95 if abs(frame).max() > 0.1 else 0.02


class Conversation(unittest.TestCase):
    def setUp(self):
        self.heard = []              # what "speech-to-text" returns next
        self.replies = []            # what the "model" writes next
        self.notes = []
        case = self

        async def stream(system, history, note=None, quick=False):
            case.notes.append(note or "")
            for sentence in case.replies.pop(0):
                if isinstance(sentence, Exception):
                    raise sentence
                yield sentence

        async def prime(*_):
            pass

        def transcribe(audio, fast=False, vocabulary=None):
            return "" if fast else (case.heard[0] if len(case.heard) == 1 else case.heard.pop(0))

        def speak(text, *_):
            return Speech(b"RIFF" + bytes(60), 1.0)

        patches = [
            mock.patch("app.voice.session.SileroVad", FakeVad), mock.patch("app.voice.session.speak", speak),
            mock.patch("app.voice.session.speak_cached", speak), mock.patch("app.services.stt.transcribe_samples", transcribe),
            mock.patch("app.services.llm.stream_sentences", stream), mock.patch("app.services.llm.prime", prime),
            mock.patch("app.services.evaluation._call_ollama", return_value=REPORT),
        ]
        for p in patches:
            p.start()
            self.addCleanup(p.stop)
        self.client = new_client()
        sign_up(self.client, f"v-{uuid.uuid4().hex[:8]}@test.io", "Voice")
        self.iid = self.new_interview()

    def new_interview(self, minutes=5):
        r = self.client.post(f"{V1}/interviews", json={"job_role": "ML Engineer", "minutes": minutes})
        return r.json()["id"]

    def connect(self, iid=None, client=None, **kw):
        return (client or self.client).websocket_connect(f"/ws/interviews/{iid or self.iid}", **kw)

    def until(self, ws, kind, **fields):
        """Reads events up to the one asked for, playing whatever is said on the way."""
        for _ in range(300):
            m = json.loads(ws.receive_text())
            self.seen.append(m)
            if m["type"] == "say" and self.play:
                ws.send_json({"type": "playing", "turn": m["turn"], "line": m["line"]})
            if m["type"] == "say_end" and self.play:
                ws.send_json({"type": "played", "turn": m["turn"]})
            if m["type"] == kind and all(m.get(k) == v for k, v in fields.items()):
                return m
        self.fail(f"never saw {kind} {fields}")

    def start(self, ws):
        self.seen, self.play = [], True
        self.until(ws, "ready")
        ws.send_json({"type": "begin"})

    def say(self, ws, loud=12, quiet=45):
        for _ in range(loud):
            ws.send_bytes(LOUD)
        for _ in range(quiet):
            ws.send_bytes(QUIET)
            time.sleep(0.002)

    def saved(self, iid=None):
        with SessionLocal() as db:
            rows = db.query(InterviewMessage).filter_by(interview_id=iid or self.iid).order_by(InterviewMessage.sequence_number)
            return [(m.speaker.value, m.content) for m in rows]

    def test_a_whole_exchange_hands_free(self):
        self.replies = [["Hello, I'm Maya.", "What do you do?"], ["That's a great answer.", "How did you test it?"]]
        self.heard = ["I train models for a bank and look after them in production every day."]
        with self.connect() as ws:
            self.start(ws)
            self.until(ws, "state", state="listening")
            self.say(ws)
            self.assertEqual(self.until(ws, "answer")["text"], self.heard[0])
            self.until(ws, "state", state="listening")
            ws.send_json({"type": "end"})
            self.assertEqual(self.until(ws, "ended")["status"], "QUIT")
        rows = self.saved()
        self.assertEqual([who for who, _ in rows], ["AI", "USER", "AI"])
        self.assertEqual(rows[0][1], "Hello, I'm Maya. What do you do?")
        self.assertIn("How did you test it?", rows[2][1])
        self.assertNotIn("great answer", rows[2][1])
        self.assertIn("left", self.notes[1])
        with SessionLocal() as db:
            timings = db.get(Interview, self.iid).turn_metrics
        self.assertTrue(timings and {"transcribe", "first_sound"} <= set(timings[0]), timings)

    def test_cutting_in_keeps_only_what_was_heard(self):
        self.replies = [["Hello there.", "A long question that never gets finished?"], ["Sure, go ahead."]]
        self.heard = ["Sorry, may I ask something about the role first?"]
        with self.connect() as ws:
            self.start(ws)
            self.play = False
            first = self.until(ws, "say", line=0)
            self.until(ws, "say_end")
            ws.send_json({"type": "playing", "turn": first["turn"], "line": 0})
            self.until(ws, "started")
            time.sleep(1.05)                 # the first line is one second long
            self.play = True
            self.say(ws, loud=20)
            self.until(ws, "hush")
            self.until(ws, "answer")
            self.until(ws, "state", state="listening")
        rows = self.saved()
        self.assertNotIn("never gets finished", rows[0][1])
        self.assertEqual(rows[1], ("USER", self.heard[0]))
        self.assertIn("cut in", self.notes[1])

    def test_an_okay_does_not_take_the_turn(self):
        self.replies = [["Hello there.", "What do you do?"]]
        self.heard = ["Okay."]
        with self.connect() as ws:
            self.start(ws)
            self.play = False
            turn = self.until(ws, "say_end")["turn"]
            ws.send_json({"type": "playing", "turn": turn, "line": 0})
            self.say(ws, loud=20)            # right as the first line starts
            self.until(ws, "hush")
            self.play = True
            again = self.until(ws, "say")
            self.assertGreater(again["turn"], turn)
            self.until(ws, "state", state="listening")
        self.assertEqual([who for who, _ in self.saved()], ["AI"])
        self.assertIn("What do you do?", self.saved()[0][1])

    def test_carrying_on_after_a_pause_extends_the_answer(self):
        self.replies = [["What do you do?"], ["Never spoken because they carried on?"], ["How big was it?"]]
        self.heard = ["I build pipelines for a living.", "And I also run the monitoring."]
        with self.connect() as ws:
            self.start(ws)
            self.until(ws, "state", state="listening")
            self.play = False
            self.say(ws)
            self.until(ws, "answer")
            self.play = True
            self.say(ws, loud=20)
            self.assertEqual(self.until(ws, "answer")["text"], "I build pipelines for a living. And I also run the monitoring.")
            self.until(ws, "state", state="listening")
        self.assertEqual([who for who, _ in self.saved()], ["AI", "USER", "AI"])

    def test_asking_to_repeat_gets_the_same_question(self):
        self.replies = [["Hello, I'm Maya.", "What do you do at the bank?"]]
        self.heard = ["Sorry, could you say that again?"]
        with self.connect() as ws:
            self.start(ws)
            self.until(ws, "state", state="listening")
            self.say(ws)
            self.until(ws, "answer")
            self.assertEqual(self.until(ws, "say")["text"], "Of course. What do you do at the bank?")

    def test_model_trouble_can_be_retried(self):
        self.replies = [["Hello, what do you do?"], [llm.LLMError("Ollama is down")], ["And before that?"]]
        self.heard = ["I am a data engineer at a hospital these days."]
        with self.connect() as ws:
            self.start(ws)
            self.until(ws, "state", state="listening")
            self.say(ws)
            self.assertIn("Ollama is down", self.until(ws, "error")["detail"])
            self.until(ws, "state", state="stuck")
            ws.send_json({"type": "retry"})
            self.until(ws, "state", state="listening")
        self.assertEqual(self.saved()[-1], ("AI", "And before that?"))

    def test_time_up_says_goodbye_and_ends(self):
        self.replies = [["Hello, what do you do?"]]
        with self.connect() as ws:
            self.start(ws)
            self.until(ws, "state", state="listening")
            with mock.patch.object(LiveInterview, "remaining", lambda _self: 0):
                self.assertEqual(self.until(ws, "ended")["status"], "TIME_EXPIRED")
        self.assertIn("time", self.saved()[-1][1])

    def test_typed_answers_pause_and_picking_up_later(self):
        self.replies = [["Hello, what do you do?"], ["What is hard about it?"], ["Welcome back, go on?"]]
        with self.connect() as ws:
            self.start(ws)
            self.until(ws, "state", state="listening")
            ws.send_json({"type": "text", "text": "I teach."})
            self.until(ws, "answer")
            self.until(ws, "state", state="listening")
            ws.send_json({"type": "pause"})
            self.until(ws, "state", state="paused")
        with SessionLocal() as db:
            interview = db.get(Interview, self.iid)
            self.assertEqual(interview.status.value, "PAUSED")
            before = interview.started_at
        time.sleep(0.3)
        with self.connect() as ws:
            self.start(ws)
            self.until(ws, "state", state="listening")
        with SessionLocal() as db:
            interview = db.get(Interview, self.iid)
            self.assertEqual(interview.status.value, "ACTIVE")
            self.assertGreaterEqual((interview.started_at - before).total_seconds(), 0.3)

    def test_strangers_are_turned_away(self):
        other = new_client()
        sign_up(other, f"o-{uuid.uuid4().hex[:8]}@test.io", "Other")
        for kw in ({"client": other}, {"client": new_client()}, {"headers": {"origin": "https://evil.example"}}):
            with self.assertRaises(WebSocketDisconnect):
                with self.connect(**kw):
                    pass


if __name__ == "__main__":
    unittest.main()
