# 0012. React, built to files that FastAPI serves

**Choice:** React 19, TypeScript, Tailwind 4 and Vite in `frontend/`. The build goes to
`app/static/dist`, and FastAPI serves it. `scripts/run.sh` rebuilds only when something changed.

**Why not Next.js**, as the roadmap first said: its strength is rendering pages on a server for
search engines. Here every page except the first needs a login, and it would mean running and
deploying a second server next to Python.

**What it gives:** one program to start, one address, no cross-site rules to configure, and the
login cookie stays out of reach of JavaScript.

**Speed:** each page's code loads when it is first opened. File names contain a hash, so
browsers keep them for good; the page itself is always checked for a newer version.

**Working on the pages:** run the server, then `npm run dev` in `frontend/` for instant updates.
