# Progress

What is finished and what is left. Updated with every step.

| Step | What | Status |
|------|------|--------|
| 1 | Groundwork: latest packages, migrations, known fixes | Done |
| 2 | Natural voice and hands-free turns | Next |
| 3 | Smarter interviewer and a typed JSON API | To do |
| 4 | New React design on every page | To do |
| 5 | Practice center, bookmarks, PDF export | To do |
| 6 | Quality checks, limits, real-browser tests | To do |
| 7 | Release: Docker, licence, README, docs | To do |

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
