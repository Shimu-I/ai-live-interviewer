#!/bin/bash
# One-time setup: creates a virtual environment and installs dependencies.
# Run from the project root: ./scripts/setup.sh
set -e
cd "$(dirname "${BASH_SOURCE[0]}")/.."

python3 -m venv .venv
source .venv/bin/activate
pip install --upgrade pip
pip install -r requirements.txt

if [ ! -f .env ]; then
  cp .env.example .env
  echo "Created .env from .env.example. The defaults work as they are."
fi

bash scripts/build-frontend.sh

echo "Setup complete. Run the app with: ./scripts/run.sh"
