# Accounts, privacy and safety

**What you see.** Sign up with an email and a password. Nobody else can open your interviews.

**How it works.** Passwords are stored as bcrypt hashes. The login is a cookie that scripts can't read,
signed with a key made on your computer. Your sound is turned into text on your computer and isn't
stored; the text of the conversation is. The database is one file, `ai_live_interviewer.db`.

After setup, the app sends nothing to other companies' servers. If a voice or hearing model is
missing, it is downloaded once.

**In the code:** `app/api/accounts.py`, `app/limits.py`, `app/config.py`, `app/main.py` (headers).
**Decisions:** [0003](../decisions/0003-private-login-secret.md),
[0018](../decisions/0018-limits-and-headers.md)
