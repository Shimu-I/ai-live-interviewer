# 0018. Limits and security headers

**Limits** (`app/limits.py`)

| What | Limit |
|---|---|
| Wrong passwords for one account, from one address | 8 in 15 minutes |
| Wrong passwords from one address | 40 in 15 minutes |
| New accounts from one address | 20 an hour |
| Work for the AI (feedback, transcripts, reading aloud, rewriting reports) | 40 in 10 minutes per person |
| Interviews | 10 a day per person (`MAX_DAILY_INTERVIEWS_PER_USER`) |

Wrong passwords count per account *and* address, so nobody can lock you out from elsewhere.
The counts are in memory: enough for one server process, gone after a restart.

**Behind a proxy**, start uvicorn with `--proxy-headers` and the proxy's address in
`--forwarded-allow-ips`, or everyone shares the proxy's address.

**Headers:** pages may only load things from this app, can't be put in a frame, and only this
site may use the microphone. That is also why the theme script is a file and not inline.
