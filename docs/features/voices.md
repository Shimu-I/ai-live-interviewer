# Interviewers and voices

**What you see.** Maya, Claire, Marcus, Emma and George. You can hear each one on the start page and
when you set up an interview; the robot speaks along.

**How it works.** Kokoro turns text into sound on your processor. Before that, text is rewritten the
way people say it (numbers, short forms, symbols). Common phrases are kept ready so they play at
once. If Kokoro's files are missing, Piper speaks instead, and sounds plainer.

**In the code:** `app/services/speech.py`, `app/voice/say.py`, `frontend/src/lib/listen.ts`,
`frontend/src/components/Robot.tsx`.
**Decision:** [0005](../decisions/0005-kokoro-voice.md)
