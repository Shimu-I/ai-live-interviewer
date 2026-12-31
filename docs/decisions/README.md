# Engineering decisions

One file per decision: what we chose, why, and what it costs us. Newest at the bottom.
Decisions D1 to D10, made before this folder existed, are in [ROADMAP.md](../ROADMAP.md).

| # | Decision |
|---|----------|
| [0001](0001-latest-versions-pinned.md) | Latest package versions, pinned exactly |
| [0002](0002-database-migrations.md) | Alembic migrations that run at start-up |
| [0003](0003-private-login-secret.md) | A private login secret, generated on first start |
| [0004](0004-recover-unfinished-reports.md) | Unfinished reports are written after a restart |
| [0005](0005-kokoro-voice.md) | Kokoro for the voice, Piper as fallback |
| [0006](0006-one-live-connection.md) | One live connection, with the server deciding turns |
| [0007](0007-notes-at-the-end.md) | Changing notes go at the end of the prompt |
| [0008](0008-reactions-and-filters.md) | Instant reactions, and rules enforced in code |
| [0009](0009-code-directs-the-interview.md) | Code directs the interview, the model finds the words |
| [0010](0010-word-matching-for-the-resume.md) | Word matching, not embeddings, to use the resume |
| [0011](0011-typed-api.md) | A typed API that the front end's types come from |
| [0012](0012-react-served-by-fastapi.md) | React, built to files that FastAPI serves |
| [0013](0013-sound-in-the-browser.md) | How the browser handles sound |
| [0014](0014-design-rules.md) | The design rules every page follows |
| [0015](0015-practice-questions.md) | Which questions are saved, and how a new answer is judged |
| [0016](0016-pdf-through-the-browser.md) | The PDF is made by the browser |
| [0017](0017-checking-the-ai.md) | How the AI itself is checked |
| [0018](0018-limits-and-headers.md) | Limits and security headers |
| [0019](0019-browser-tests.md) | Browser tests with a stand-in AI |
| [0020](0020-scores-from-facts.md) | Scores are worked out from facts about each answer |
| [0021](0021-docker-and-licence.md) | Docker without the models, and the MIT licence |
| [0022](0022-questions-from-published-lists.md) | Preparation questions come from published lists |
| [0023](0023-one-frame-that-grows.md) | One menu around every page, and a size that grows with the screen |
| [0024](0024-shared-parts.md) | Every page is built from the same parts |
| [0025](0025-a-strategy-not-an-answer.md) | A strategy, not an answer, and who writes which part |
| [0026](0026-topics-from-your-papers.md) | The resume and job description decide what is asked |
