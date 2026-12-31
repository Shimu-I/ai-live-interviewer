# Third-party software

The code in this repository is under the [MIT licence](LICENSE). It uses the software below,
which keeps its own licence. None of it is copied into the repository: the setup scripts
download it to your computer.

| What | Used for | Licence |
|---|---|---|
| Kokoro-82M (model) | The natural voice | Apache-2.0 |
| kokoro-onnx | Runs Kokoro | MIT |
| phonemizer | Turns text into sounds for Kokoro | **GPL-3.0** |
| espeakng-loader, eSpeak NG | Pronunciation for phonemizer | eSpeak NG is **GPL-3.0-or-later**; the loader package names no licence |
| piper-tts | The fallback voice | **GPL-3.0-or-later** |
| faster-whisper, CTranslate2, Whisper models | Speech to text | MIT |
| Silero VAD (inside faster-whisper) | Hears when you talk | MIT |
| pypdf | Reads uploaded PDF files | BSD-3-Clause |
| ONNX Runtime | Runs the voice models | MIT |
| Ollama | Runs the language model | MIT |
| Llama 3.2 (model) | The interviewer and the report | Llama 3.2 Community License |
| FastAPI, Pydantic, SQLAlchemy, Alembic, PyJWT | The server | MIT |
| Uvicorn, HTTPX, NumPy | The server | BSD-3-Clause (NumPy also bundles parts under other permissive licences) |
| bcrypt | Passwords | Apache-2.0 |
| React, React Router, TanStack Query, Motion, Tailwind CSS, Vite | The pages | MIT |
| Lucide | Icons | ISC |
| Plus Jakarta Sans | The typeface | OFL-1.1 |

**If you pass on a built copy**, such as a Docker image or an installer, it contains the GPL
packages above, and the GPL's conditions then apply to that copy. Sharing the source code or
running the app yourself doesn't trigger this. This is a summary, not legal advice.
