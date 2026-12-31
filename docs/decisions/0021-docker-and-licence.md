# 0021. Docker without the models, and the MIT licence

**Docker:** the image holds the app and the built pages, not the AI models. Ollama runs in its own
container, and the voice files come from the `voices` folder. That keeps the image under 1 GB, and
models can be swapped without a new build. The database and the login key live in a volume. The
port is only open on this computer; a server needs HTTPS in front, also for the microphone.

**MIT licence** for the code in this repository: short, well known, and lets anyone learn from it.

**Watch out:** two voice packages are GPL. Sharing this source code is fine, but a built image
contains them, so passing on an image means following the GPL for it. That is why CI builds the
image and doesn't publish it. Details: [THIRD_PARTY_NOTICES.md](../../THIRD_PARTY_NOTICES.md).
