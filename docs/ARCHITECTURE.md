# How it fits together

```mermaid
flowchart LR
  subgraph Browser
    P[React pages]
    M[Microphone and player]
  end
  subgraph Server[FastAPI on your computer]
    A[JSON API]
    L[Live conversation]
    R[Report writer]
    D[(SQLite)]
  end
  P -- HTTP --> A
  M <-- WebSocket --> L
  L --> H[Silero and Whisper: hearing]
  L --> O[Ollama: Llama 3.2]
  L --> K[Kokoro: voice]
  L -- interview ended --> R
  R --> O
  A & L & R --> D
```

| Folder | What is in it |
|---|---|
| `app/api/` | The JSON API and its types. Interactive docs at `/docs` |
| `app/routers/` | The live WebSocket, and serving the pages |
| `app/voice/` | The conversation: turns, plan, spoken text |
| `app/services/` | Speech, hearing, the language model, reports, practice, dashboard numbers |
| `app/models/`, `migrations/` | The database and its changes, applied when the app starts |
| `frontend/src/` | The pages. `api/types.ts` is generated from the API by `scripts/make_types.py` |
| `tests/`, `frontend/e2e/`, `evals/` | Tests, browser tests, and the check of the AI itself |

Rules that keep it simple:

- **Logic that can be plain code is plain code.** Turn taking, the plan, scores and dashboard numbers
  have no model or database in them, so they are tested directly.
- **The server decides, the browser shows.** The state of the conversation lives on the server, so a
  dropped connection or a reload picks up where it was.
- **One process.** Limits and running conversations are kept in memory. More than one server process
  would need a shared store.
