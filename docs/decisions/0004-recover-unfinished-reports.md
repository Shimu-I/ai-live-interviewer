# 0004. Unfinished reports are written after a restart

**Choice:** at start-up the app looks for reports still marked `PENDING` and writes them one
at a time (`resume_unfinished` in `app/services/evaluation.py`).

**Why:** a report is written in the background after the interview. If the server stopped
in those minutes, the report stayed on "being written" forever.

**Cost:** the first minutes after such a restart are busier. A job queue would be sturdier,
but is too much for an app that runs on one computer.
