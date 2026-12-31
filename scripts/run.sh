#!/bin/bash
# Builds the pages if they changed, then starts the app.
#   ./scripts/run.sh          normal use
#   ./scripts/run.sh --dev    also restarts the server when Python code changes
set -e
cd "$(dirname "${BASH_SOURCE[0]}")/.."
bash scripts/build-frontend.sh
source .venv/bin/activate
echo "Open http://localhost:8000 in your browser (NOT 0.0.0.0 - the mic is blocked there)"
if [ "$1" = "--dev" ]; then set -- --reload --reload-dir app; fi
exec uvicorn app.main:app --host 127.0.0.1 --port "${PORT:-8000}" "$@"
