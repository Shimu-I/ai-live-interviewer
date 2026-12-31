# 0011. A typed API that the front end's types come from

**Choice:** `/api/v1` with Pydantic models for everything in and out (`app/api/schemas.py`).
The TypeScript types are generated from it.

**Why:** if a field is renamed in Python, the front end stops compiling, instead of breaking
for a user.

**Small safety choices:** someone else's interview gives the same "not found" as one that
doesn't exist. A wrong email and a wrong password give the same message and take equally
long. The details of a failed report go to the log, not to the page.
