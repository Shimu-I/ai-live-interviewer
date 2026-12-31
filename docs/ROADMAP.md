# AI Live Interviewer — Roadmap, Decisions and Progress

*Last updated: 31 December 2026. The plan below was carried out in seven larger steps, which are
described in [PROGRESS.md](PROGRESS.md). The background and older step details are kept as they were.*

This is the "where are we and where are we going" file. Come back to it any time.
It records **the goal**, **what exists today**, **every decision with the reason behind
it**, and a **numbered list of steps** with their status. After each step, this file is
updated in the same patch (see "How this file is kept up to date" at the bottom).

---

## 1. The goal

> A polished, free AI mock-interview platform for AI and ML roles: natural voice
> interviews with live captions, feedback in the same screen, and a personal dashboard
> that shows where you are weak and how to grow. Anyone can run it locally for free,
> and we host as much of it online as the free tiers honestly allow.

### Success looks like
- You speak and **your words appear as you say them**; the interviewer's words appear as
  it speaks.
- When the interview ends, **the report appears right there** next to the transcript.
- Roles include AI Engineer, ML Engineer, Data Scientist, Research Assistant, LLM
  Engineer, RAG Engineer and NLP Engineer, each with questions specific to that role.
- A modern, good-looking home page and app.
- Other people can use it, without it costing you money.
- **Portfolio-grade:** a React + TypeScript + Tailwind front end on a typed Python API, automated
  checks on every push (CI), and visible AI-engineering work: retrieval over your resume and the
  job description, an evaluation harness that measures the AI's quality, and live metrics.

---

## 2. Status key and the numbered plan (the tracker)

Status: **DONE**, **NEXT** (what we do now), **PLANNED**.
Step numbers never change once given, so "step 7" always means the same thing.

| # | Step | Status |
|---|------|--------|
| 1 | Foundation: specs, docs, git history, patch tooling | DONE |
| 2 | Python app: accounts, database, interview setup page | DONE |
| 3 | Free local voice stack: Ollama (LLM), faster-whisper (speech to text), Piper (text to speech) | DONE |
| 4 | Live interview: streaming replies, wrap-up warning and time-up cutoff | DONE |
| 5 | AI performance report, per-user dashboard, transcript download | DONE |
| 6 | Voice-file fix: voice lookup in `voices/`, auto-download, clear errors | DONE |
| 7 | **Live captions that keep up** (you and the interviewer) | DONE |
| 8 | AI and ML role pack with role-specific focus topics | DONE, 14 roles |
| 9 | New front end foundation (Next.js, Tailwind, shadcn/ui) with a redesigned home page | DONE with Vite instead of Next.js ([0012](decisions/0012-react-served-by-fastapi.md)) |
| 10 | Interview screen in the new front end, with the report in the same screen | DONE |
| 11 | Dashboard and report pages in the new front end | DONE |
| 12 | Provider switch: local, in-browser or free API for the AI parts | PLANNED |
| 13 | Hosting: Docker, PostgreSQL, migrations, free online deployment | PARTLY: Docker, migrations. Online hosting is PLANNED |
| 14 | Interview "brain": topic tracking, follow-up engine, adaptive difficulty | DONE |
| 15 | Practice center, bookmarks, PDF export | DONE |
| 16 | Security, usage limits and polish for public use | DONE |
| 17 | GitHub Actions CI: checks on every push, status badge (`docs/CI_CD.md`) | DONE |
| 18 | API-first backend: typed JSON API under `/api/v1`, OpenAPI contract | DONE |
| 19 | RAG over your resume and the job description (embeddings and retrieval) | DONE with word matching instead of embeddings ([0010](decisions/0010-word-matching-for-the-resume.md)) |
| 20 | Evaluation harness for the interviewer and the report writer (offline scorecards, run in CI) | DONE ([EVALUATION.md](EVALUATION.md)); run by hand, not in CI, because it needs the real model |
| 21 | Observability: per-turn latency and quality metrics, logs, a metrics view | PARTLY: reply times are saved with each interview, no page shows them yet |
| 22 | Portfolio polish: architecture diagram, demo video, case-study README, screenshots | DONE except the demo video |

**Order of work as planned on 5 December 2026 (history):**
17 CI, then 18 API-first backend, then 9 React foundation and home page, then 10 interview screen
(**step 7, the live captions, is built here, inside the new screen**), then 11 dashboard and report,
then 8 roles, then the AI-engineering showcase (19, 20, 21), then 12 provider switch, 13 hosting
and CD, 14 interview brain, 15 practice center, 16 security, and finally 22 portfolio polish.

**Why this order:** the goal is now a portfolio-grade React + TypeScript application. We build CI
first, so every later step is checked automatically on GitHub (I cannot build or type-check a
React app in my own workspace, but GitHub's machines can). Next comes the typed JSON API, so the
React app is built once against a stable contract. The live captions are built inside the new
interview screen instead of the old one, so we do not build them twice. The AI-engineering
showcase (retrieval, evaluation, observability) comes right after the core experience works.
Hosting comes later because what we can host depends on the front end and the provider switch.

---

## 3. What exists today (after step 6)

| Part | Technology | Notes |
|------|-----------|-------|
| Backend | FastAPI (Python) | All AI logic lives here |
| Database | SQLite via SQLAlchemy | One file; new tables are created automatically |
| Pages | Jinja HTML, plain CSS, a little JavaScript | Server-rendered, forest-green theme |
| Language model | Ollama (`llama3.2` by default) | Local, free |
| Speech to text | faster-whisper (`base.en`) | Local, free, not a streaming model |
| Text to speech | Piper (`en_US-lessac-medium`) | Local, free, voice kept in `voices/` |
| Accounts | Cookie + JWT, bcrypt passwords | No external provider |
| Tests | `unittest`, integration checks, Node checks | See "Handy commands" |

Main features working: sign up and log in, interview setup (role, type, difficulty,
length, optional resume and job description), live voice interview with streaming
sentences, wrap-up and time-up interruptions, AI performance report written in the
background, personal dashboard, report page, transcript download (`.md`, `.txt`).

---

## 4. Decisions: what we choose, and why

### D1. Live captions for *you* (step 7)

**Problem.** Your words lag. Whisper is not a streaming model: every draft re-reads your
whole recording, so it gets slower the longer you talk.

| Option | Pros | Cons |
|--------|------|------|
| A. Streaming recognizer on the server (Vosk or sherpa-onnx) | Free, private, works in every browser, words in about 0.3 s | Live captions slightly less accurate than Whisper; one more model to download (about 40-50 MB for a small English model) |
| B. Browser speech recognition (Web Speech API) | Instant, no server load | Chrome and Edge only; sends your audio to Google; Brave blocks it; not "local" |
| C. Keep re-running Whisper on chunks (today) | Already built | The lag you are seeing; slower with long answers |

**Choice: A**, with Whisper still writing the accurate *final* transcript.
**Why:** it is the only option that is free, private, local and fast at once. B can be added
later as an optional extra for hosted mode, because it moves the work to the visitor's
browser (see D4).

### D2. Live text for the *interviewer* (step 7)

**Problem.** Today the text is tied to the voice. On a CPU the voice cannot start until the
model has written a whole sentence and Piper has turned it into audio, so the first words
appear late.

**Choice:** stream the text to the screen **as the model writes it**, and start the voice
after the first short phrase instead of the first full sentence. Later sentences are
prepared while the earlier ones play.
**Why:** it is the biggest speed-up available on a CPU without changing hardware.
**Trade-off:** the text can run slightly ahead of the voice (about a second). A smaller
model (for example `llama3.2:1b`) is a further option if it is still too slow.

### D3. Report in the same screen (step 10)

**Choice:** after the interview, the right-hand panel gets two tabs, **Transcript** and
**Report**. The report fills in when the AI has finished writing it. The separate report
page stays for the dashboard history.
**Why:** you asked for it, and it is easier to read the feedback next to what you said.
It is simple, but it is built in the new front end (step 10) so we don't build it twice.

### D4. Hosting with a local model (steps 12 and 13)

**The honest answer:** the website and dashboard can be hosted for free. The AI engine for
many people at once cannot, realistically. Each voice interview keeps a CPU core busy
(this is my estimate, not a measurement), and the free servers have very little CPU.

Free-tier facts, checked on 5 December 2026 (**these change often, re-check before
relying on them**):

| Provider | What the free tier gives | Why it does or does not fit |
|----------|-------------------------|------------------------------|
| Render | Free web service sleeps after 15 minutes idle; local files (including a SQLite file) are lost on restart or redeploy; free Postgres expires after 30 days; about 512 MB RAM | Fine for the website and API; **not** for the AI models; needs an outside database |
| Hugging Face Spaces | Free CPU hardware is 2 vCPU, 16 GB RAM, 50 GB temporary disk, sleeps after 48 h idle | The docs say creating a **Docker** Space now needs a paid plan, so it is not free for us |
| Oracle Cloud "Always Free" Arm server | Reported cut in June 2026 from 4 cores / 24 GB to 2 cores / 12 GB; some Oracle pages and many tutorials still show the old numbers; a payment method is needed to sign up | The only free option with real CPU and RAM, but about one interview at a time and the rules are in flux |

Sources: `render.com/free`; `huggingface.co/docs/hub/en/spaces-overview` and
`huggingface.co/docs/hub/main/spaces-gpus`; InfoQ, "Oracle Quietly Halves Free Tier Ampere
A1 Compute Limits" (July 2026).

**Choice: one codebase, two modes.**
- **Local mode** (what you have): runs on your own computer. We add a Docker setup so
  anyone can run it with one command. Free, private, good quality.
- **Hosted mode**: the site and dashboard are hosted free. The AI parts run either **in the
  visitor's browser** (small model on their GPU, browser speech recognition, browser
  voice) or through a **free-tier AI API** (rate-limited, terms change, not local; I have
  not verified current limits, so check before choosing one).

**Why:** it is the only way "others can use it" stays free. The cost is that hosted mode
will be lower quality than your local setup, and we should say so on the site.

**Database for hosting:** SQLite is fine locally. For hosting we move to PostgreSQL with
migrations (step 13), from a free provider that does not expire (for example Neon or
Supabase; I have not verified their current limits).

### D5. Front end framework (steps 9 to 11)

**Question you asked:** can we move to a more reliable, modern framework instead of plain
HTML and CSS? **Yes.**

| Option | Pros | Cons |
|--------|------|------|
| Keep Jinja + CSS | Nothing new to run | Harder to build the live interview screen, tabs, charts and a polished design |
| **Next.js (React + TypeScript) + Tailwind CSS + shadcn/ui** | Industry standard; components, tabs, charts and animation are easy; large ecosystem; good for a public site | Two servers while developing; a bit more setup; more to deploy |
| HTMX + Tailwind | Fewer moving parts, stays Python-heavy | Weaker for live audio screens and rich interactions |
| Python-only UI frameworks (NiceGUI, Reflex) | No JavaScript | Poor fit for custom microphone and streaming screens |

**Choice: Next.js + TypeScript + Tailwind + shadcn/ui, with FastAPI staying as the backend.**
**Why:** the interview screen (live captions, orb, tabs, report) is exactly what component
frameworks are good at, and a good-looking public site needs a strong design toolkit. All
the AI logic, the database and the API stay in Python, so what you already know still
matters.
**How we limit the risk:** migrate one page at a time. The old pages keep working until each
one is replaced. In development you run two commands (`./scripts/run.sh` for the backend
and `npm run dev` for the front end). Node 20 appears to be installed already on your
machine.

### D6. Roles (step 8)

**Choice:** add AI Engineer, Machine Learning Engineer, Data Scientist, Research Assistant,
LLM Engineer, RAG Engineer and NLP Engineer at the top of the role list, and give each a
**role profile**: the topics the interviewer must probe. See section 6.
**Why:** a role name alone gives generic questions. A profile makes them specific, and the
same profiles feed the topic tracker in step 14.

### D7. Home page (step 9)

**Choice:** redesign it in the new front end: a hero with a live-interview preview, a
"how it works" section, the AI and ML roles as cards, feature highlights and a sample
report, with a modern look in the existing forest-green theme.
**Why:** doing it now in the old pages would mean doing it twice.

### D8. CI/CD (step 17, and step 13 for CD)

**Choice:** GitHub Actions for CI now; CD later through the hosting platforms plus an optional
Docker release workflow. Details and how to read the results: `docs/CI_CD.md`.
**Why:** it is free for public repositories, it is where recruiters look (a green badge shows the
project is tested), and it checks the React app for us before we ever run it.
**Trade-off:** CI cannot judge voice quality or answer quality; the evaluation harness (step 20) covers
AI quality.

### D9. The React application architecture (steps 18, 9, 10, 11)

**Choice:**
- **API-first backend (step 18):** FastAPI exposes a typed JSON API under `/api/v1` (accounts, roles,
  interviews, dashboard, reports). FastAPI publishes an OpenAPI description, and the front end
  **generates its TypeScript types from it**, so a backend change that breaks the front end is caught
  by the type checker and by CI.
- **Front end:** Next.js (App Router) with TypeScript in strict mode, Tailwind CSS, shadcn/ui
  components, TanStack Query for server data, and Recharts for the dashboard charts.
- **Same-origin proxy:** in development the front end proxies `/api` to FastAPI, so login cookies work
  and the microphone keeps working on `localhost`.
- **Tests:** Vitest for components and logic, and Playwright end-to-end tests for the interview screen
  later.
- **Migration:** page by page. The old pages keep working until each one is replaced.
**Why:** this is the standard, employer-recognised stack, and the typed contract between Python and
TypeScript is itself a good thing to show in a portfolio.

### D10. The AI-engineering showcase (steps 19, 20, 21)

What makes this more than a CRUD app with a chatbot. Each item is something an employer can read and
verify.

| Step | What we build | What it shows |
|------|---------------|---------------|
| 19 RAG | Split your resume and the job description into chunks, embed them locally, retrieve the most relevant chunks for each question, and ground the interviewer in them | Embeddings, chunking, vector search, grounding, retrieval evaluation (recall@k) |
| 20 Evaluation harness | A fixed set of sample interviews and answers; scripted checks that score the interviewer's questions and the report writer (score calibration, JSON validity, consistency); a scorecard published from CI | Evaluating LLM systems, regression testing for prompts and models |
| 21 Observability | Per-turn timings (time to first word, speech latency), token counts, model used, and a metrics view; structured logs | Measuring and tuning an AI system's latency and cost |

**Why:** it turns "I used a local LLM" into "I built, measured and improved an AI system".
**Honest limit:** with a small local model, scores are indicative, not exact; the harness shows
trends and regressions, not absolute truth.

---

## 5. Step details

### Step 7 — Live captions that keep up (NEXT)

**You (the candidate):**
1. The browser captures the microphone with an AudioWorklet, converts it to 16 kHz mono
   audio and sends small frames (about 100 ms) over a WebSocket.
2. The server runs a streaming recognizer (Vosk, or sherpa-onnx if it is more accurate)
   and sends back partial words immediately. The screen shows them with no artificial
   typing delay.
3. The server keeps the audio. When you press Stop, Whisper transcribes it once for the
   accurate final text. There is no second upload.
4. **Fallback:** if the WebSocket or the model is not available, the current draft method
   still works.

**The interviewer:**
1. The server sends the model's text to the browser as it is written.
2. The voice starts after the first short phrase; later sentences are prepared while
   earlier ones play.
3. Timing is logged in the terminal (time to first word, time to first sound).

**Targets (goals to measure, not guarantees):** your words appear within about half a
second of being spoken; the interviewer's first words appear within a few seconds of the
model starting.
**Risks:** live captions are less accurate than the final transcript; a smaller model may
still be needed for speed on your CPU.
**Done when:** you can speak a 30-second answer and see the words keep up, and the
interviewer's text starts quickly.

### Step 8 — AI and ML role pack

Add the seven roles, grouped on the setup page as "AI and ML", "Software and product" and
"Business", with role profiles (section 6) injected into the interviewer's instructions.
**Done when:** choosing "RAG Engineer" gives questions about chunking, retrieval and
evaluation, not generic ones.

### Step 9 — New front end foundation and home page

Create `frontend/` (Next.js, TypeScript, Tailwind, shadcn/ui). Backend requests go to
FastAPI through a proxy so login cookies and microphone permission keep working on
`localhost`. Rebuild the layout, sign up and log in, setup page and the new home page.
**Done when:** the new home page and sign-in flow work end to end against the existing
backend.

### Step 10 — Interview screen with the report in the same screen

Rebuild the live interview in the new front end, with Transcript and Report tabs. Reuse the
audio and streaming logic from step 7 as a plain module so it does not depend on the UI
framework.
**Done when:** you finish an interview and read the report without leaving the screen.

### Step 11 — Dashboard and report pages

Rebuild the dashboard (charts, skill breakdown, history) and the stand-alone report page.

### Step 12 — Provider switch

Put each AI part (language model, speech to text, text to speech) behind a small
interface with several providers: local (today), in-browser, and free API. Pick by
setting. This is what makes hosted mode possible.

### Step 13 — Hosting

Docker setup for self-hosting; PostgreSQL with migrations; free deployment of the site and
API; a clear "what works in hosted mode" note. Re-check free-tier terms first.

### Step 14 — Interview "brain" (from the original spec)

Track which topics are covered, choose follow-ups by priority, adapt difficulty, detect
STAR structure in behavioural answers, and use the resume and job description more deeply.

### Step 15 — Practice center, bookmarks, PDF export

Practise weak or unanswered questions again, save questions for later, export reports and
transcripts as PDF.

### Step 16 — Security, limits and polish

Rate limits and usage caps, input checks, secrets handling, privacy notes, accessibility,
performance and final design polish for public use.

### Step 17 — GitHub Actions CI (DELIVERED, patch 015)

`.github/workflows/ci.yml` with three jobs (backend checks, browser logic, API smoke test), a CI
badge in the README, and `docs/CI_CD.md`. **Done when:** the Actions tab shows a green run after
`git push`. The API smoke test is the first real run of the full app outside your machine, so a
first failure there is expected to teach us something.

### Step 18 — API-first backend (NEXT)

Add `/api/v1` JSON endpoints for sign up, log in, log out, current user, role list, create and get
interview, dashboard data and report data, with typed request and response models. Keep the existing
streaming interview endpoints. Add API tests to the CI smoke test. **Done when:** everything the
current pages show can be fetched as typed JSON, and the OpenAPI description is generated and
checked in CI.

### Step 19 — RAG over your resume and the job description

Chunking, local embeddings, a small vector index, retrieval per question, and a visible "why this
question" (which resume lines it came from). Measure retrieval with recall@k on sample data.

### Step 20 — Evaluation harness

Sample interviews with known answers, automatic checks for the interviewer and report writer, and a
scorecard that CI can run and compare over time.

### Step 21 — Observability

Record time to first word, time to first sound, speech-to-text latency, tokens and model per turn;
show them in a metrics view and keep structured logs.

### Step 22 — Portfolio polish

Architecture diagram, a short demo video, screenshots, a case-study README (problem, design, trade-offs,
results, what I would do next), and a clean "run it yourself" guide.

---

## 6. Role profiles (used in step 8)

Topics the interviewer should probe for each new role. Existing roles stay as they are.

- **AI Engineer:** building AI-powered products; calling and orchestrating model APIs;
  prompt design and structured output; agents and tool use; evaluation and guardrails;
  latency and cost trade-offs; deployment and monitoring; failure handling.
- **Machine Learning Engineer:** bias and variance, overfitting, regularisation; feature
  engineering; model selection and metrics (precision, recall, ROC-AUC, calibration);
  training pipelines and experiment tracking; serving, monitoring and drift; imbalanced or
  limited data; system design for ML.
- **Data Scientist:** statistics and probability; hypothesis testing and A/B tests; SQL and
  data wrangling; modelling and evaluation; explaining results to non-technical people;
  business impact; visualisation; data quality.
- **Research Assistant:** reading and summarising papers; forming hypotheses and designing
  experiments; reproducibility (seeds, versioning, logging); baselines and ablations;
  statistical rigour; literature review and citation; academic writing; handling
  negative results.
- **LLM Engineer:** transformers and attention; tokenisation and context windows; prompting
  versus fine-tuning (LoRA, QLoRA, instruction tuning); training data curation; evaluation
  (benchmarks, LLM-as-judge, human review); inference speed (quantisation, batching, KV
  cache); serving; safety and hallucination reduction.
- **RAG Engineer:** chunking strategies; embeddings and vector databases; hybrid search and
  reranking; query rewriting; assembling context and citing sources; evaluating retrieval
  (recall@k, MRR) and answers (faithfulness, relevance); hallucination control; indexing
  pipelines and freshness; latency and cost; permissions in retrieval.
- **NLP Engineer:** text preprocessing and tokenisation; classical (TF-IDF, n-grams) versus
  neural (transformers) approaches; tasks such as classification, entity recognition,
  summarisation, question answering; metrics (F1, BLEU, ROUGE, perplexity); multilingual and
  low-resource text; annotation and dataset quality; error analysis; deployment.

---

## 7. Known limits and open questions

- The local model is small, so interview quality and report quality depend on it. A larger
  model (for example `qwen2.5:7b` via `OLLAMA_EVAL_MODEL`) writes better reports but is
  slower.
- Patch 011 and 012 were tested with stand-ins for the real AI tools; real-machine results
  come from you. If something fails, send the message from the page.
- Free-tier hosting terms change. Re-check before step 13.
- Dashboard "today" and streaks use the browser's time zone.
- Open question for step 12: which free AI API, if any, we are willing to depend on in hosted mode.

---

## 8. Handy commands

```bash
# Start the app (then open http://localhost:8000, not 0.0.0.0)
cd /mnt/DA6E520E6E51E433/projects_s/ai-live-interviewer
./scripts/run.sh

# Apply a patch (the script sits in the project folder), then upload it
bash apply-patch-0XX.sh
git push

# Run the checks
python -m unittest discover -s tests -t .
python tests/integration/check_stream_endpoints.py
python tests/integration/check_evaluation_runner.py
python tests/integration/check_tts_voice_lookup.py
node tests/js/test_voice_utils.js
node tests/js/sim_interview_flow.js

# Re-download the voice and models
./scripts/setup-local-ai.sh
```

---

## 9. Progress log

| Step | What changed | Where to look |
|------|--------------|---------------|
| 1 | Specs, docs, update tooling, clean git history | first commits in `git log` |
| 2 | FastAPI app, models, auth, landing and setup pages | early commits |
| 3 | Switched to the free local voice stack | local voice commits |
| 4 | Streaming replies, wrap-up and time-up interruptions | patch 011 |
| 5 | AI performance report, per-user dashboard, downloads | patch 011 |
| 6 | Voice lookup in `voices/`, auto-download, clear errors | patch 012 |
| — | This roadmap added | patch 013 |
| — | Contributors section and patch log added; patches run from the project folder | patch 014 |
| 17 | CI added (GitHub Actions); roadmap re-planned for React/TypeScript and an AI-engineering showcase | patch 015 |

(Add a row here after every step, with the patch number.)

---

## 10. How this file is kept up to date

After every step I will update the tracker table in section 2, add a row to the progress
log in section 9, and ship the change in the same patch, so this file always matches the
project. Every package I give you is also recorded in `docs/PATCH_LOG.md`, and you tell me
when you have applied it. Step numbers are permanent. If we add a new step, it gets the next free number and
the order is explained in section 2.
