# 0003. A private login secret, generated on first start

**Choice:** when `JWT_SECRET` is empty or still one of the published defaults, the app
generates a random key and keeps it in `.jwt_secret`, which git ignores.

**Why:** the default was in this public repository. Anyone who read it could have made a
valid login cookie for any account.

**Cost:** everyone is logged out once when the key changes. A hosted copy should set
`JWT_SECRET` itself, because its disk may be wiped on each deploy.
