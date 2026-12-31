# 0006. One live connection, with the server deciding turns

**Choice:** the browser streams the microphone over a WebSocket and plays what comes back.
All decisions are made on the server, in `app/voice/session.py`.

**Before:** click to record, click to stop, upload a file, wait. That is a walkie-talkie.

**Why on the server:** speech detection, speech-to-text, the model and the voice are already
there, so there is one place that knows whose turn it is. It can also be tested without a
browser: `tests/api/check_live_voice.py` runs whole conversations in CI with stand-in models.

**How it decides you have finished:** by silence, but the length depends on what you said.
"I used Python and" gets 2.6 seconds, a finished sentence 1.25 (`app/voice/turns.py`). If you
start again just after, your answer is extended instead of being split in two.

**Safety:** only the owner of an interview can connect, and only from this site's own pages.

**Cost:** more moving parts than file uploads, and the server holds state for each interview.
