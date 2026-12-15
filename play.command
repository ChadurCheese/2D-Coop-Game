#!/bin/bash
# One-click launcher: double-click in Finder, or run ./play.command from any folder.
# First run creates a local .venv and installs dependencies; later runs start instantly.
set -e
cd "$(dirname "$0")"

if [ ! -x .venv/bin/python ]; then
    echo "First run: setting up the game environment (needs internet once)..."
    python3 -m venv .venv
    .venv/bin/python -m pip install --quiet --upgrade pip
fi

if ! .venv/bin/python -c "import pygame" 2>/dev/null; then
    echo "Installing dependencies..."
    .venv/bin/python -m pip install --quiet -r requirements.txt
fi

exec .venv/bin/python main.py "$@"
