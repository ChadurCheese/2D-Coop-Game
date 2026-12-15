"""Persistent high scores (JSON). No pygame."""
from __future__ import annotations

import json
from pathlib import Path
from typing import Dict, Tuple

from game.settings import HIGHSCORE_PATH


def load_scores(path: Path = HIGHSCORE_PATH) -> Dict[str, int]:
    try:
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)
    except (OSError, ValueError):
        return {}
    if not isinstance(data, dict):
        return {}
    out: Dict[str, int] = {}
    for k, v in data.items():
        if isinstance(v, int) and not isinstance(v, bool):
            out[str(k)] = v
    return out


def save_scores(scores: Dict[str, int], path: Path = HIGHSCORE_PATH) -> None:
    try:
        with open(path, "w", encoding="utf-8") as f:
            json.dump(scores, f, indent=2)
    except OSError:
        pass


def get_high_score(mode_key: str, path: Path = HIGHSCORE_PATH) -> int:
    return load_scores(path).get(mode_key, 0)


def submit_score(mode_key: str, score: int, path: Path = HIGHSCORE_PATH) -> Tuple[int, bool]:
    scores = load_scores(path)
    best = scores.get(mode_key, 0)
    if score > best:
        scores[mode_key] = score
        save_scores(scores, path)
        return score, True
    return best, False
