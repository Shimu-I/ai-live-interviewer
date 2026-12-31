# 0013. How the browser handles sound

**Microphone** (`frontend/public/mic-worklet.js`, `src/voice/mic.ts`): an AudioWorklet turns the
sound into 16 kHz, 16-bit pieces of 64 ms on the browser's own audio thread, so a busy page
can't cause gaps. The browser's echo cancellation keeps the interviewer from hearing itself.

**Playback** (`src/voice/player.ts`): each sentence is decoded while the one before it is still
playing. The same loudness value moves the bars and the robot's mouth.

**Words in step with the voice** (`src/voice/words.ts`): the voice model doesn't say when each
word is spoken, so the position is estimated from word lengths. The text runs slightly ahead,
because reading along feels late otherwise.

**State** (`src/voice/live.ts`): a plain class holds the conversation and React only draws it. A
word arriving never waits for a page update, and the class is tested without a browser.

**Loud speakers:** echo cancellation can't always cope. "Let me interrupt" can be turned off
under Options; the microphone is then closed while the interviewer talks.
