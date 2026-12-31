#!/bin/bash
# Builds the React pages into app/static/dist, only when something changed.
# Run from anywhere: ./scripts/build-frontend.sh
set -e
cd "$(dirname "${BASH_SOURCE[0]}")/../frontend"
DIST=../app/static/dist

if [ -f $DIST/index.html ] && [ -z "$(find src public index.html package-lock.json vite.config.ts -newer $DIST/index.html -print -quit)" ]; then
  exit 0
fi
if ! command -v node >/dev/null || [ "$(node -p 'parseInt(process.versions.node)')" -lt 22 ]; then
  echo "Node.js 22 or newer is needed to build the pages: https://nodejs.org" >&2
  exit 1
fi
if [ ! -f node_modules/.package-lock.json ] || [ package-lock.json -nt node_modules/.package-lock.json ]; then
  npm ci --no-audit --no-fund
fi
npm run build
