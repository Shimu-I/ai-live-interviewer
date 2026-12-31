# The voice: how it speaks and hears

**What you see.** Maya, Claire, Marcus, Emma and George. You can hear each one on the start page and
when you set up an interview; the robot speaks along. In the interview you just talk, and it answers.

Everything here runs on your own computer, on the processor. No sound is sent to another service.

## The libraries

| Library | Version | What it does here |
|---|---|---|
| [kokoro-onnx](https://github.com/thewh1teagle/kokoro-onnx) | 0.7.0 | Runs **Kokoro-82M**, the natural voice |
| phonemizer, with eSpeak NG | 3.6.0 | Works out how words are pronounced, for Kokoro. Comes with kokoro-onnx |
| [piper-tts](https://github.com/OHF-Voice/piper1-gpl) | 1.9.3 | The plainer voice that takes over if Kokoro can't speak |
| [faster-whisper](https://github.com/SYSTRAN/faster-whisper) | 1.2.1 | Runs **Whisper** `base.en`, which writes down what you say |
| Silero VAD | inside faster-whisper | Notices when you are talking and when you stop |
| onnxruntime | 1.32.0 | Runs the Kokoro and Silero models. Comes with the packages above |
| numpy | 2.6.0 | Holds the sound as numbers |

The browser needs no library for sound: the microphone uses an AudioWorklet, and playing uses the
Web Audio API. Licences are in [THIRD_PARTY_NOTICES](../../THIRD_PARTY_NOTICES.md); some are GPL.

## The five voices

All five come from the same Kokoro model, so a new one needs no extra download.

| Interviewer | Kokoro voice | Accent | Speed |
|---|---|---|---|
| Maya | `af_heart` | American | 1.0 |
| Claire | `af_bella` | American | 0.97 |
| Marcus | `am_michael` | American | 1.0 |
| Emma | `bf_emma` | British | 1.0 |
| George | `bm_george` | British | 1.0 |

## How we added it

1. **First version.** Piper spoke and Whisper listened, with a button to press for each answer. It
   worked, but the voice was flat and it felt like a walkie-talkie.
2. **A natural voice.** Kokoro became the main voice and Piper stayed as the fallback.
   `scripts/setup-local-ai.sh` downloads the Kokoro files into `voices/` and checks that they aren't damaged.
3. **Text for the ear.** Before speaking, `say.py` rewrites text the way people say it: "C++" becomes
   "C plus plus", "95%" becomes "95 percent". It also adds a short breath after each sentence.
4. **No button.** Silero VAD scores every 32 ms of sound, and `turns.py` decides how long to wait: about
   1.25 seconds after a finished sentence, up to 2.6 after "and" or "because".
5. **No long silence.** A short reaction plays at once, and the reply is spoken sentence by sentence
   while the language model is still writing. Short fixed phrases are kept, so they play instantly.
6. **Cutting in.** If you start talking, it stops and listens.
7. **A face.** The robot's mouth follows the loudness of the sound that is playing.

## From your voice to its answer

```text
microphone -> Silero VAD -> Whisper -> language model -> say.py -> Kokoro -> speaker
              (talking?)    (text)     (Ollama)          (spoken    (sound)
                                                          form)
```

## Change it

- **Add an interviewer:** add a line to `INTERVIEWERS` in `app/services/speech.py` with one of
  [Kokoro's voices](https://huggingface.co/hexgrad/Kokoro-82M/blob/main/VOICES.md), and a colour in `HUE` in
  `frontend/src/components/Robot.tsx`.
- **Fix how a word is said:** add it to `_SPOKEN` in `app/voice/say.py`.
- **Settings in `.env`** (copy `.env.example`): `TTS_ENGINE="piper"` always uses Piper, `PIPER_VOICE` picks its voice,
  and `WHISPER_MODEL` picks the listening model.

## In the code

| File | What it holds |
|---|---|
| `app/services/speech.py` | The five interviewers, Kokoro, and the switch to Piper |
| `app/services/tts.py` | Piper |
| `app/services/stt.py` | Whisper |
| `app/voice/say.py` | Written text to spoken text, and the pauses |
| `app/voice/vad.py`, `turns.py` | Hearing speech, and whose turn it is |
| `app/voice/session.py` | The whole conversation |
| `frontend/src/voice/`, `frontend/public/mic-worklet.js` | Microphone and playback in the browser |

**Why we chose this:** [Kokoro, with Piper as fallback](../decisions/0005-kokoro-voice.md),
[one live connection](../decisions/0006-one-live-connection.md),
[instant reactions](../decisions/0008-reactions-and-filters.md),
[sound in the browser](../decisions/0013-sound-in-the-browser.md).
