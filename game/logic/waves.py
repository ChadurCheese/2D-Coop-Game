"""Wave generation."""
from __future__ import annotations

import random
from dataclasses import dataclass
from typing import List

from game.settings import BOSS_EVERY, ENEMY_STATS, HEIGHT, PLAY_TOP


@dataclass
class SpawnEntry:
    time: float
    kind: str
    y: float


def is_boss_wave(wave: int) -> bool:
    return wave > 0 and wave % BOSS_EVERY == 0


def generate_wave(wave: int, rng: random.Random, num_players: int = 2) -> List[SpawnEntry]:
    if is_boss_wave(wave):
        entries = [SpawnEntry(0.0, "warden", PLAY_TOP + (HEIGHT - PLAY_TOP) / 2 - ENEMY_STATS["warden"]["h"] / 2)]
        for i in range(2 * (wave // BOSS_EVERY)):
            h = ENEMY_STATS["skitter"]["h"]
            entries.append(SpawnEntry(4.0 + 0.4 * i, "skitter", rng.uniform(PLAY_TOP, HEIGHT - h)))
        entries.sort(key=lambda s: s.time)
        return entries

    if num_players >= 2:
        count = min(4 + 2 * wave, 28)
    else:
        count = min(3 + wave + wave // 2, 20)
    kinds = ["skitter"]
    weights = [5]
    if wave >= 2:
        kinds.append("rammer")
        weights.append(3)
    if wave >= 3:
        kinds.append("lancer")
        weights.append(2)
    step = max(0.35, 1.2 - 0.05 * wave)
    entries = []
    for i in range(count):
        kind = rng.choices(kinds, weights=weights, k=1)[0]
        h = ENEMY_STATS[kind]["h"]
        entries.append(SpawnEntry(i * step, kind, rng.uniform(PLAY_TOP, HEIGHT - h)))
    entries.sort(key=lambda s: s.time)
    return entries
