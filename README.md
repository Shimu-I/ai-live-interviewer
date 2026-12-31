# AI Live Interviewer

[![CI](https://github.com/Shimu-I/ai-live-interviewer/actions/workflows/ci.yml/badge.svg)](https://github.com/Shimu-I/ai-live-interviewer/actions/workflows/ci.yml)
[![Licence: MIT](https://img.shields.io/badge/licence-MIT-0b8a5f)](LICENSE)

**Practise job interviews out loud with an AI that listens, follows up and gives honest feedback. Free, and everything stays on your own computer.**

![The start page](docs/images/home.png)

| The interview | Your report |
|---|---|
| ![A live interview with a transcript](docs/images/interview.png) | ![A report with scores for five skills](docs/images/report.png) |
| **Prepare** | **Your progress** |
| ![Questions to prepare for a job](docs/images/prepare.png) | ![The dashboard](docs/images/dashboard.png) |
| **Set it up your way** | **Practise the weak answers** |
| ![Picture tiles for the job, type, level and length, with a preview](docs/images/setup.png) | ![Saved questions with their scores](docs/images/practice.png) |
| **Questions from your resume and the job ad** | **How to approach each question** |
| ![Topics found in a resume and a job description](docs/images/papers.png) | ![Four steps for one answer, with one still missing](docs/images/strategy.png) |

<sub>The people and scores in these pictures are made up.</sub>

## Overview

You pick a role and an interviewer, add your resume if you like, and start talking. There is no
button to hold: it hears when you are done, waits while you think, and you can interrupt it. Its
next question comes from what you just said. Afterwards you get a report on every answer, and the
weak ones are saved so you can try them again.

## Tech stack

| Part | Built with |
|---|---|
| Pages | React 19, TypeScript 7, Tailwind CSS 4, Vite 8, Motion |
| Server | Python 3.12, FastAPI, WebSockets, SQLAlchemy 2, Alembic, SQLite |
| Interviewer | Llama 3.2 through Ollama |
| Voice | Kokoro (Piper as the fallback) |
| Hearing | faster-whisper, Silero VAD |
| Tests | unittest, Vitest, Playwright, axe, GitHub Actions |

## The problem and the solution

**The problem.** Reading lists of questions doesn't prepare you for talking. A practice partner
is hard to find, coaching is expensive, and most tools ask fixed questions in a robotic voice, or
send your voice and resume to someone else's server.

**The solution.** A spoken conversation that behaves like one, on your own computer:

- **It takes turns like a person.** It reacts at once, waits longer when your sentence isn't
  finished, and lets you cut in.
- **Code directs, the AI finds the words.** A plan decides which topic comes next and when to dig
  deeper, so a small free model stays on track.
- **Scores you can explain.** They are worked out from facts about each answer: did you answer,
  how concretely, why, and with what result.

## Features

- Real questions to prepare with for 14 jobs, with links to their sources, no account needed
- A start page you can try at once: pick a job, press a topic, hear the voices
- Five interviewers with natural voices and a colour of their own, any role, and any length up to two hours
- Live captions and a transcript, pause and continue later, type instead of talking
- Questions about your own resume and job description: upload a PDF or Word file and see the topics first
- A strategy for every question: four steps to build your answer with, and which ones you already had
- A visual report: a chart of your answers, five skills, and feedback on each one; save it as a PDF
- A dashboard with your progress and what keeps coming up
- Practice for weak and bookmarked questions, spoken or typed
- One menu and one look on every page, larger on large screens
- Light and dark, phone and desktop, keyboard and screen reader

Each one is described in [docs/features](docs/features/README.md).
How the voice was built, and with which libraries: [the voice](docs/features/voices.md).

## Run it

You need Linux, Python 3.12 or newer, Node.js 24, [Ollama](https://ollama.com), and about 3 GB of
free space. It was built and measured on a Ryzen 5 laptop without a graphics card.

**New here?** The [user guide](docs/USER_GUIDE.md) explains every step, from opening the app to reading
your report.

```bash
git clone https://github.com/Shimu-I/ai-live-interviewer.git && cd ai-live-interviewer
./scripts/setup.sh            # Python and Node packages
./scripts/setup-local-ai.sh   # the AI models, once
./scripts/run.sh              # then open http://localhost:8000
```

<details>
<summary><b>With Docker</b></summary>

Put `kokoro-v1.0.onnx` and `voices-v1.0.bin` from the
[Kokoro release](https://github.com/thewh1teagle/kokoro-onnx/releases/tag/model-files-v1.0) in a
folder called `voices`, then:

```bash
docker compose up --build
```

The first start downloads the language model. Your data stays in a Docker volume.
</details>

<details>
<summary><b>For developers</b></summary>

`./scripts/run.sh --dev` restarts on changes. How it fits together:
[docs/ARCHITECTURE.md](docs/ARCHITECTURE.md). Running the checks: [docs/CI_CD.md](docs/CI_CD.md).
Why things are the way they are: [docs/decisions](docs/decisions/README.md).
</details>

## Limitations

- English only.
- It judges how well an answer is built, not whether every technical detail is right. The model is
  small, so treat scores as a guide.
- Speed depends on your computer. On the laptop above a reply starts about 2 seconds after you stop
  talking, and a report takes a few minutes.
- Loud speakers can make it hear itself. Use headphones, or turn off "Let me interrupt" in Options.
- The browser only allows the microphone on `localhost` or over HTTPS.
- It runs on your computer. There is no hosted version yet.

## Future plans

- A hosted version, with a choice of AI provider
- Interviews in more languages
- Bigger local models for better judgement, picked to fit your computer
- Coding and whiteboard questions
- Speaking pace and pauses in the report

What has been done so far: [docs/PROGRESS.md](docs/PROGRESS.md).

## Contributors

- **[Shimu-I](https://github.com/Shimu-I)**: idea, product, design direction and decisions
- **[Claude](https://claude.com/claude-code)** (Anthropic): code, tests and documentation

Ideas and bug reports are welcome in [Issues](https://github.com/Shimu-I/ai-live-interviewer/issues).
For a change, open a pull request; the checks run by themselves.

## Licence

[MIT](LICENSE). The voices and models have their own licences, some of them GPL:
[THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md).
