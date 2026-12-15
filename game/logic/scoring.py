"""Score, combo multiplier and versus match tracking."""
from __future__ import annotations

from typing import List, Optional

from game.settings import COMBO_STEP, COMBO_WINDOW, MAX_MULTIPLIER, VERSUS_ROUNDS_TO_WIN


class ScoreKeeper:
    def __init__(self, num_players: int) -> None:
        self.score = 0
        self.combo = 0
        self.multiplier = 1
        self.combo_timer = 0.0
        self.kills: List[int] = [0] * num_players

    def add_kill(self, points: int, player_index: int) -> int:
        awarded = points * self.multiplier
        self.score += awarded
        if 0 <= player_index < len(self.kills):
            self.kills[player_index] += 1
        self.combo += 1
        self.multiplier = min(MAX_MULTIPLIER, 1 + self.combo // COMBO_STEP)
        self.combo_timer = COMBO_WINDOW
        return awarded

    def add_bonus(self, points: int) -> None:
        self.score += points

    def break_combo(self) -> None:
        self.combo = 0
        self.multiplier = 1
        self.combo_timer = 0.0

    def update(self, dt: float) -> None:
        if self.combo > 0:
            self.combo_timer -= dt
            if self.combo_timer <= 0:
                self.break_combo()


class MatchScore:
    def __init__(self, rounds_to_win: int = VERSUS_ROUNDS_TO_WIN) -> None:
        self.rounds_to_win = rounds_to_win
        self.wins: List[int] = [0, 0]
        self.round_number = 1

    def record_round(self, winner: Optional[int]) -> None:
        if winner is not None:
            self.wins[winner] += 1
        self.round_number += 1

    @property
    def match_winner(self) -> Optional[int]:
        for i, w in enumerate(self.wins):
            if w >= self.rounds_to_win:
                return i
        return None

    @property
    def is_over(self) -> bool:
        return self.match_winner is not None
