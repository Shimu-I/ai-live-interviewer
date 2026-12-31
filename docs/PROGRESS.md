# Progress

What is finished and what is left. Updated with every step.

| Step | What | Status |
|------|------|--------|
| 1 | Groundwork: latest packages, migrations, known fixes | Done |
| 2 | Natural voice and hands-free turns | Done |
| 3 | Smarter interviewer and a typed JSON API | Done |
| 4 | New React design on every page | Done |
| 5 | Practice center, bookmarks, PDF export | Done |
| 6 | Quality checks, limits, real-browser tests, more interaction | Done |
| 7 | Release: Docker, licence, README, docs | Done |
| 8 | Prepare pages, custom length, menu everywhere, visual report | Done |
| 9 | One look for every page | Done |
| 10 | Answer strategies, and topics from your resume and job description | Done |

Each step has a GitHub issue and a pull request. The reasons behind choices are in
[decisions/](decisions/README.md). The older 22-step plan, with more background, is
[ROADMAP.md](ROADMAP.md).

## Step 1: Groundwork (done)

- Every Python package upgraded and pinned.
- Database migrations; an existing database is adopted without losing data.
- Private login secret instead of the public default. You need to log in again once.
- Reports interrupted by a restart are finished automatically.
- The daily interview limit and the maximum length are enforced.
- The unused OpenAI realtime route is gone. It referred to settings that no longer existed.
- The newer roadmap and the CI badge, lost when patch 014 was re-applied after 015, are back.

## Step 2: Natural voice (done)

- Kokoro voice with five interviewers to choose from; Piper is the fallback.
- You just talk. The interviewer hears when you start, waits when you pause to think, and
  answers when you are done.
- You can interrupt it. "Okay" or "mm-hm" doesn't stop it for good: it carries on.
- A short, varied reaction plays at once while the real reply is being written.
- One question at a time, no empty praise, and no slowdown in long interviews.
- Pause and continue later, or type an answer instead of speaking.

Measured on a Ryzen 5 7430U without a graphics card, with a synthetic candidate talking in
real time (`tests/live/talk.py`, a handful of turns, so read these as rough figures):

| What | Before | Now |
|------|--------|-----|
| Re-reading the conversation each turn | 2.0 s, growing to 3.4 s after three turns | about 1.1 s, steady |
| First sound after you stop talking | not measured (you had to click first) | 1.5 to 1.9 s |
| Interviewer stops when you cut in | not possible | about 0.5 s |

## Step 3: Smarter interviewer and typed API (done)

- 14 roles, seven of them in AI and machine learning, each with its own topics.
- Every interview has a plan. Code decides when to dig deeper, when to change the subject and
  when to go easier or harder; the model finds the words.
- Questions link to the part of your resume or the job description that fits the topic.
- "Could you repeat that?" gets the same question again, straight away.
- `/api/v1`: a typed JSON API for accounts, setting up, reports and the dashboard.

## Step 4: New React design (done)

- Every page is new: start page, accounts, setup, live interview, report and dashboard. Light
  and dark, desktop and phone, keyboard and screen reader.
- The interviewer has a living face: it blinks, looks up while it thinks, and its mouth
  follows the sound of its own voice. Its words appear as they are spoken.
- A microphone test and a voice preview before you start. One screen from hello to report.
- If the connection drops, the page reconnects and the interview goes on.
- One server and one address: FastAPI serves the built pages. The old templates are gone.
- Checked with a real browser holding a spoken interview: the reply started 1.8 seconds after
  the candidate stopped, in both of the two turns.

## Step 5: Practice center (done)

- Answers that scored under 70 are saved for practice when a report is written.
- Try one again out loud or by typing. You see what worked, what to add, a stronger version
  built from your own words, and whether you improved. From 75 it counts as done.
- Bookmark any question from a report, or add your own.
- "Save as PDF" gives a clean report with the whole transcript.
- Feedback on one spoken answer took 18 seconds on the same computer (one try).

## Step 6: Quality, safety and more interaction (done)

- Browser tests hold a whole spoken interview, pause, lose the connection, practise and print,
  on every pull request. Every page is checked for accessibility, light and dark.
- The AI has a scorecard of its own: [EVALUATION.md](EVALUATION.md).
- Scores now come from simple facts about each answer instead of a number the AI made up.
- Limits on password guessing and on work for the AI, and strict security headers.
- How long each reply took is saved with the interview.
- The robot's eyes follow your pointer, and it speaks when you preview a voice, also on the
  start page. Chart points open their report. "Say again" and keyboard shortcuts in the
  interview. Scores count up, with a small celebration for a new best.

## Step 7: Release (done)

- A Docker image and a compose file with everything in it, built and started on every pull request.
- MIT licence, and a list of the licences of everything the app uses.
- A new README with pictures of the real app, one page for each [feature](features/README.md), and
  [how it fits together](ARCHITECTURE.md).
- Speech recognition no longer asks the internet for a newer version at every start.

## Step 8: Prepare, and a report you can see (done)

- [Prepare](features/prepare.md): real questions for all 14 jobs with their sources, open without an
  account. The interviewer covers the same topics.
- Any length from 2 to 120 minutes. Long interviews have enough topics.
- The menu is on every page after logging in, also on the start page and during an interview.
- The report shows its results as charts and signs next to the text, and can be written again.
- Two unfair marks fixed, found in a real interview.

## Step 9: One look for every page (done)

- One menu bar on every page, in the same place, also after scrolling. On a phone it's along the
  bottom, and everything grows with a large screen ([0023](decisions/0023-one-frame-that-grows.md)).
- A lively [start page](features/start-page.md) that is one screen to try, plus three examples.
- The [New interview page](features/setup.md) uses pictures and shows a preview.
- Every page uses the same shared parts ([0024](decisions/0024-shared-parts.md)).

## Step 10: Strategies and your own papers (done)

- The report and the Practice page show [how to approach each question](features/strategy.md), with cues from the local
  model ([0025](decisions/0025-a-strategy-not-an-answer.md)).
- Upload a resume and a job description and see [what will be asked about them](features/setup.md)
  ([0026](decisions/0026-topics-from-your-papers.md)).

## What is left

These are ideas for later, not unfinished work:

- Hosting it online. That needs a choice of AI provider, because free servers can't run the model.
- A page that shows the saved reply times.
- A demo video.
