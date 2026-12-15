"""Keyboard bindings and a seeded random input source for headless runs."""
from __future__ import annotations

import random
from typing import Dict, List

import pygame

from game.logic.entities import InputState

CONTROLS: List[Dict[str, List[int]]] = [
    {
        "up": [pygame.K_w], "down": [pygame.K_s], "left": [pygame.K_a], "right": [pygame.K_d],
        "fire": [pygame.K_v, pygame.K_SPACE], "dash": [pygame.K_b, pygame.K_LSHIFT],
    },
    {
        "up": [pygame.K_UP], "down": [pygame.K_DOWN], "left": [pygame.K_LEFT], "right": [pygame.K_RIGHT],
        "fire": [pygame.K_KP0, pygame.K_SLASH], "dash": [pygame.K_KP1, pygame.K_PERIOD],
    },
]


def _any(keys, codes) -> bool:
    return any(keys[c] for c in codes)


def read_player(keys, index: int) -> InputState:
    c = CONTROLS[index]
    return InputState(
        up=_any(keys, c["up"]), down=_any(keys, c["down"]),
        left=_any(keys, c["left"]), right=_any(keys, c["right"]),
        fire=_any(keys, c["fire"]), dash=_any(keys, c["dash"]),
    )


class RandomInput:
    """Deterministic pseudo-random input, used for smoke tests."""

    def __init__(self, seed: int) -> None:
        self.rng = random.Random(seed)
        self._state: Dict[int, InputState] = {}
        self._timer: Dict[int, float] = {}

    def read(self, index: int, dt: float = 1.0 / 60.0) -> InputState:
        t = self._timer.get(index, 0.0) - dt
        if t <= 0.0 or index not in self._state:
            t = self.rng.uniform(0.3, 0.7)
            self._state[index] = InputState(
                up=self.rng.random() < 0.3, down=self.rng.random() < 0.3,
                left=self.rng.random() < 0.3, right=self.rng.random() < 0.4,
                fire=self.rng.random() < 0.6, dash=self.rng.random() < 0.1,
            )
        self._timer[index] = t
        return self._state[index]


def is_up(event) -> bool:
    return event.type == pygame.KEYDOWN and event.key in (pygame.K_UP, pygame.K_w)


def is_down(event) -> bool:
    return event.type == pygame.KEYDOWN and event.key in (pygame.K_DOWN, pygame.K_s)


def is_confirm(event) -> bool:
    return event.type == pygame.KEYDOWN and event.key in (pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_SPACE)


def is_back(event) -> bool:
    return event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE
