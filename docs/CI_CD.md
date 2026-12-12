# CI/CD — automatic checks and (later) automatic deployment

*Added in patch 015.*

**CI** (continuous integration) means: every time you push code, GitHub runs the project's
checks on a clean machine and tells you if something broke. **CD** (continuous delivery or
deployment) means: when the checks pass, the new version is published automatically.

**Today: CI is on, CD is planned.** CD needs somewhere to deploy to, and that choice belongs
to roadmap steps 12 and 13. Details are in section 5.

---

## 1. What CI checks

The workflow is `.github/workflows/ci.yml`. It runs on every push to `master` or `main`, on
every pull request, and on demand. GitHub-hosted runners are free for public repositories.

| Job | What it does | Needs the real AI tools? |
|-----|--------------|--------------------------|
| **Backend checks (Python)** | Syntax check; 40 unit tests of the core logic (sentence splitting, timing, metrics, report parsing, dashboard analytics); integration checks that run the real route code with stand-ins for the database and the AI tools | No |
| **Browser logic (Node)** | Syntax check of the interview page's JavaScript; helper tests; a simulated interview that is interrupted mid-answer by the wrap-up warning and then the time-up cutoff | No |
| **API smoke test (real FastAPI + SQLite)** | Starts the real app in-process with a temporary database; signs up two users; creates an interview; writes the report (with a canned reply instead of Ollama); checks the dashboard, the downloads, login and logout, the login redirect, and that one user **cannot** see another user's interview | No |

None of these jobs needs Ollama, Whisper, Piper or a microphone. What CI **cannot** check:
how the voice sounds, whether your microphone works, how fast your CPU answers, or how good
the AI's questions and reports are. Those stay manual for now (step 20 adds an evaluation
harness for the AI's quality).

**First-run note.** The smoke test is the first time the real routes, templates and database
run together outside your machine. If it fails on the first run, that is useful information,
not a disaster: open the failed run, copy the red error text and send it to Claude.

---

## 2. How to see the results

1. Push your commits: `git push`
2. Open the repository on GitHub and click the **Actions** tab.
3. Click the latest run named **CI**. Each job shows a green tick or a red cross.
4. Click a red job, then the red step, to read the error.

The badge at the top of the README shows the latest result for the default branch.

To run a check by hand: Actions tab, **CI**, **Run workflow**.

---

## 3. Run the same checks on your own computer

```bash
cd /mnt/DA6E520E6E51E433/projects_s/ai-live-interviewer
source .venv/bin/activate

python -m compileall -q app tests
python -m unittest discover -s tests -t . -v
python tests/integration/check_stream_endpoints.py
python tests/integration/check_evaluation_runner.py
python tests/integration/check_tts_voice_lookup.py
node tests/js/test_voice_utils.js
node tests/js/sim_interview_flow.js

# the API smoke test (needs the packages from requirements.txt)
python -m unittest discover -s tests/api -t . -p "check_*.py" -v
```

---

## 4. Troubleshooting

- **"refusing to allow a Personal Access Token to create or update workflow ... without
  `workflow` scope"** when you push. GitHub protects workflow files. Either push over SSH,
  or create a new token with the `workflow` permission, or upload `.github/workflows/ci.yml`
  once through the GitHub website. After that, normal pushes work.
- **The Actions tab is empty.** Check Settings, Actions, General, and make sure Actions are
  allowed for this repository. Then push again.
- **A job fails only on GitHub.** The runner is a clean machine, so it exposes things that
  work on yours only because of leftover files (for example a voice file or a `.env`). That
  is the point of CI. Send Claude the error.
- **Actions show a Node 20 deprecation warning.** The workflow uses the current `v6` actions,
  which run on Node 24, so this should not appear.

---

## 5. How CD (deployment) will work — planned, not enabled yet

CD is added at roadmap step 13, after the React front end and the provider switch (step 12),
because what we can deploy depends on both. The plan:

| Part | Where | How it deploys |
|------|-------|----------------|
| React front end | A free static/CDN host such as Vercel or Cloudflare Pages | The host watches the GitHub repository and publishes on every merge; pull requests get preview links. (Not verified here: check their current free terms.) |
| FastAPI backend | Render's free web service, or a Docker image | Render rebuilds on every push to the default branch; or a release workflow builds a Docker image and publishes it to the GitHub Container Registry on a version tag |
| Database | A free PostgreSQL provider that does not expire | Migrations run automatically at deploy time |

**Rule:** deployment only happens after CI is green. Secrets (database URL, API keys) live in
GitHub or the host's secret settings, never in the repository. `.env` stays ignored by git.

Free tiers have real limits (see `docs/ROADMAP.md`, decision D4), so the hosted version will
be a smaller, browser-based or API-based version of the app. Your local version stays the
full-quality one.

---

## 6. Later improvements

- Add a front-end job (lint, type-check, build, tests) when the React app arrives (step 9).
- Add end-to-end browser tests (Playwright) for the interview screen.
- Run the AI evaluation harness (step 20) on a schedule and publish its scorecard.
- Turn on Dependabot for automatic dependency update pull requests.
- Require CI to pass before merging (branch protection).
