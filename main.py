from __future__ import annotations

import sys

try:
    import pygame  # noqa: F401
except ImportError:
    sys.exit(
        "pygame is not installed for this Python.\n"
        "Easiest fix: run ./play.command from the 2D-Coop-Game folder "
        "(it sets everything up), or use .venv/bin/python main.py."
    )

from game.app import run

if __name__ == "__main__":
    run()
