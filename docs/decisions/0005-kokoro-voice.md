# 0005. Kokoro for the voice, Piper as fallback

**Choice:** Kokoro-82M (full precision, 326 MB) speaks. If its files are missing or it fails,
Piper takes over (`app/services/speech.py`).

**Why:** Piper is fast but flat, which was the main complaint. Kokoro has far more natural
rhythm and still runs on a normal processor.

**Measured here, with six threads:** about 0.27 s of work per second of speech. The compressed
92 MB version was no faster, so we keep the better-sounding one.

**Text for the ear:** the screen shows "C++" and "95%", the voice gets "C plus plus" and
"95 percent" (`app/voice/say.py`).

**Cost:** a bigger download, and more work per sentence than Piper. The Kokoro model is
Apache-2.0, but it needs `phonemizer`, which is GPL. See the licence notes in the README.
