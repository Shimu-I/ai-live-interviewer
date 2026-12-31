# 0002. Alembic migrations that run at start-up

**Choice:** every table change is a numbered file in `migrations/versions/`. The app applies
missing ones when it starts (`app/migrate.py`).

**Why:** `create_all` only makes missing tables. It never adds a column to a table that
already exists, so new features would have broken existing databases.

**Existing databases:** they have tables but no version stamp. The app marks them as
`0001` (the baseline) and upgrades from there. This was checked on a copy of a real
database: all rows were kept.

**Cost:** running several server processes at once would need the upgrade moved to a
separate deploy step.
