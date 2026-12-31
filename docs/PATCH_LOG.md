# Patch Log — everything delivered, applied and discussed

> **Closed on 31 December 2026.** Since then changes are made directly in the project and go through
> pull requests on GitHub, one for each step in [PROGRESS.md](PROGRESS.md). Patches 015 to 017 were
> found in the project when that work began. What follows is history.

*Last updated: 5 December 2026, with patch 017.*

This file is the record of every package Claude has given Shimu, whether it was applied,
and what we discussed and decided along the way. A new row is added with every patch.

**How "Applied" is judged.** Claude cannot see Shimu's computer, so the status comes from
the chat:

- **Confirmed**: Shimu showed terminal output or a screenshot that proves it ran.
- **Assumed**: later screenshots suggest it was applied, but nothing proves it directly.
- **Waiting**: delivered, no confirmation yet.
- **Replaced**: delivered but superseded by a later package before it mattered.

---

## 1. The numbers

| Count | Total |
|-------|-------|
| Packages delivered (all kinds), including patch 017 | **23** |
| Patches proper (10 update zips + patch scripts 011 to 017) | **17** |
| Applied, confirmed | 15 |
| Applied, assumed | 2 |
| Replaced by a later package | 3 |
| Waiting for confirmation | 3 (patches 015, 016 and 017) |
| Discussions logged (section 3) | 17 |

Git commits so far: 26 from `commit-history.sh`, 12 from patch 011, 3 from patch 012, 2 from
patch 013 and 3 from patch 014: **46**. Patch 015 adds 5 more (51), patch 016 adds 4 (55), and patch 017 adds 5 (**60**), once all
are applied and pushed.

---

## 2. Ledger (oldest first)

| # | Package | What it did | Applied? |
|---|---------|-------------|----------|
| 1 | `ai-live-interviewer-foundation.zip` | First foundation: specs, docs, update tooling (original Next.js / NestJS plan) | Replaced by #2 when we switched to Python |
| 2 | `ai-live-interviewer.zip` | Python (FastAPI) rebuild: accounts, database, landing and setup pages | Confirmed |
| 3 | `update-001.zip` | Fix: ignore unknown `.env` variables | Confirmed |
| 4 | `update-002.zip` | Live voice interview, first version (paid OpenAI Realtime) | Confirmed |
| 5 | `update-003.zip` | Fix: signup crash (replaced passlib with bcrypt) | Confirmed |
| 6 | `update-004.zip` | Fix: sticky nav bar and mismatched pill buttons | Assumed |
| 7 | `update-005.zip` | Free local voice stack: Ollama, faster-whisper, Piper | Confirmed |
| 8 | `update-006.zip` | Faster replies, custom interview length, transcript beside the orb, clearer mic errors | Confirmed |
| 9 | `update-007.zip` | End-interview flow: confirmation, summary panel, cancel link | Assumed |
| 10 | `update-008.zip` | Redirect `0.0.0.0` to `localhost` so the microphone works | Confirmed |
| 11 | `update-009.zip` | Show real speech-to-text errors | Confirmed |
| 12 | `update-010.zip` | Fix speech-to-text decoding crash | Confirmed |
| 13 | `ai-live-interviewer-full.zip` | Whole project through update 010 in one file | Confirmed |
| 14 | `ai-live-interviewer-history.bundle` | 13-commit git history | Tried, replaced by #16 |
| 15 | `setup-github-history.sh` | One-command git history for a new repository | Replaced by #16 |
| 16 | `commit-history.sh` | 26-commit history, pushed to GitHub | Confirmed |
| 17 | `apply-patch-011.sh` | Live streaming text, wrap-up and time-up interruptions, AI performance report, per-user dashboard (12 commits) | Confirmed |
| 18 | `apply-patch-012.sh` | Piper voice lookup in `voices/`, auto-download, clear errors (3 commits) | Confirmed |
| 19 | `apply-patch-013.sh` | Roadmap with decisions and 16-step tracker (2 commits) | Confirmed |
| 20 | `apply-patch-014.sh` | Contributors section, this patch log, patch scripts kept out of git status (3 commits) | Confirmed |
| 21 | `apply-patch-015.sh` | GitHub Actions CI, API smoke test, CI/CD guide, README badge, roadmap re-plan, patch log (5 commits) | Waiting |
| 22 | `apply-patch-016.sh` | At time up the candidate finishes their answer, then the interviewer concludes; new closing phrase; four simulated-interview tests (4 commits) | Waiting |
| 23 | `apply-patch-017.sh` | Dashboard redesign: skill radar, focus plan, strength chips and recurring-issue cards instead of long text lists (5 commits) | Waiting |

---

## 3. Discussion log

What we talked through, and what came out of it.

| # | Topic | Outcome |
|---|-------|---------|
| D-01 | Project definition | Shimu accepted every feature from two earlier ChatGPT planning conversations; Claude acts as architect and developer |
| D-02 | How updates are delivered | One master folder; updates as ZIP plus manifest, later as patch scripts that also make git commits |
| D-03 | Stack | Switched from Next.js / NestJS to Python (FastAPI), because Shimu knows Python and wanted it simpler |
| D-04 | Cost | No paid APIs: dropped OpenAI Realtime, built the free local voice stack |
| D-05 | Look and feel | Minimal, readable, forest-green theme; layout fixes (sticky nav, pills, transcript beside the orb) |
| D-06 | Microphone | `0.0.0.0` blocks the microphone; the app now redirects to `localhost` |
| D-07 | Speech-to-text errors | Fixed the audio decoding crash by decoding audio ourselves |
| D-08 | Git and GitHub | Wanted many separate, well-named commits; history rebuilt; commits credited to Shimu's account; stray branches and the 60 MB voice file kept out |
| D-09 | Commit email and privacy | Git uses its saved identity; the GitHub `noreply` address keeps a real email private |
| D-10 | New features (patch 011) | Word-by-word live text, wrap-up and time-up interruptions, AI performance report, per-user dashboard |
| D-11 | Voice file error (patch 012) | Voice found by absolute path in `voices/`, auto-download, clearer errors |
| D-12 | Repository check | 26 commits, one branch, no large files; Claude cannot push to GitHub from the chat |
| D-13 | Roadmap talk (patch 013) | Caption lag causes, report in the same screen, free hosting facts, new AI and ML roles, front-end framework, home page; 16-step tracker |
| D-14 | Contributors and records (patch 014) | Names and roles recorded; this log started; patch scripts run from the project folder |
| D-15 | CI/CD and a React/TypeScript app (patch 015) | CI added now, CD planned with hosting; roadmap re-planned: typed API first, then React, then an AI-engineering showcase |
| D-16 | Ending an interview (patch 016) | Keep the "time is almost up" interruption as is; at zero let the person finish their answer, then the interviewer concludes |
| D-17 | Too much text on the dashboard (patch 017) | The dashboard worked (reports and analytics showed up); the feedback lists were a wall of text, so they became a radar, a focus plan, chips and grouped issue cards |

---

## 4. How patches are applied now

Patch scripts sit **in the project folder** (not in Downloads). From there:

```bash
cd /mnt/DA6E520E6E51E433/projects_s/ai-live-interviewer
bash apply-patch-0XX.sh      # writes the files and makes the git commits
git push                     # uploads them
```

The script finds the project from the folder you run it in, backs up every file it replaces
into `backups/patch-0XX/`, and makes one git commit per group of changes using your saved
git name and email. From patch 014 on, it also tells git to ignore patch scripts, so they
never show up in `git status` and never get committed by accident.

---

## 5. Keeping this file up to date

With every patch, Claude adds a row to the ledger (section 2), updates the numbers (section 1)
and logs any new discussion (section 3). After you apply a patch, tell Claude, so its status
changes from **Waiting** to **Confirmed**.
