# The spoken interview

**What you see.** The robot asks, you talk. There is no button to hold. "I'm done" is there if you
don't want to wait, and you can mute, pause, ask to hear the question again, or type.
Keys: D done, R say again, M mute, P pause.
The menu stays within reach. Choosing something in it pauses the interview and asks first; you can
continue later from the dashboard.

**How it works**

1. The browser sends sound over a WebSocket. A small model scores every 32 ms for speech.
2. While you talk, Whisper writes live captions.
3. When you go quiet, the wait depends on how your sentence ended: about 1 second after a finished
   one, up to 2.6 seconds after "and", "because" or a comma.
4. A short reaction ("Mm, I see.") plays at once while the language model writes the reply, which is
   spoken sentence by sentence as it arrives.
5. If you cut in, it stops, and only what you heard is kept in the transcript. "Okay" or "mm-hm"
   doesn't take the turn.

After 12 seconds of silence it says "Take your time", after 30 it offers to ask differently. Near the
end it warns you, and an answer that is still running gets up to two more minutes.

**In the code:** `app/voice/session.py` (the conversation), `turns.py` (turn rules), `vad.py`
(hearing speech), `app/routers/live.py` (the WebSocket), `frontend/src/voice/`.
**Decisions:** [0006](../decisions/0006-one-live-connection.md),
[0008](../decisions/0008-reactions-and-filters.md), [0013](../decisions/0013-sound-in-the-browser.md)
