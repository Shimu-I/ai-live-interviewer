# 0019. Browser tests with a stand-in AI

**Choice:** Playwright drives the real pages against the real server (`frontend/e2e`), while
`tests/browser_server.py` replaces only the models. Loud sound counts as speech.

**Why:** the hard parts are timing, sound and turns, which need a browser. The real models are
too big and too slow for GitHub's machines, and would answer differently each time.

**What isn't covered:** how the voice sounds and how good the questions are. `tests/live/talk.py`
and `evals/run.py` are for that, on a computer with the models.
