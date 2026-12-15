"""Plain data entities and geometry helpers."""
from __future__ import annotations

import math
from dataclasses import dataclass, field
from typing import Dict, Tuple

from game.settings import (
    BULLET_DAMAGE,
    BULLET_H,
    BULLET_W,
    POWERUP_BLINK_TIME,
    POWERUP_LIFETIME,
    POWERUP_SIZE,
    SHIP_H,
    SHIP_W,
)


@dataclass
class InputState:
    up: bool = False
    down: bool = False
    left: bool = False
    right: bool = False
    fire: bool = False
    dash: bool = False


@dataclass
class Player:
    index: int
    x: float
    y: float
    facing: int
    max_hp: int
    bounds: Tuple[float, float, float, float]
    spawn: Tuple[float, float]
    hp: int = -1
    w: float = SHIP_W
    h: float = SHIP_H
    state: str = "alive"
    fire_cooldown: float = 0.0
    dash_cooldown: float = 0.0
    dash_time: float = 0.0
    dash_dir: Tuple[float, float] = (1.0, 0.0)
    invuln: float = 0.0
    hit_flash: float = 0.0
    shield: float = 0.0
    triple: float = 0.0
    rapid: float = 0.0
    down_timer: float = 0.0
    revive_progress: float = 0.0

    def __post_init__(self) -> None:
        if self.hp < 0:
            self.hp = self.max_hp

    @property
    def alive(self) -> bool:
        return self.state == "alive"

    @property
    def is_dashing(self) -> bool:
        return self.dash_time > 0

    @property
    def center(self) -> Tuple[float, float]:
        return (self.x + self.w / 2, self.y + self.h / 2)


@dataclass
class Bullet:
    x: float
    y: float
    vx: float
    vy: float
    owner: int
    damage: int = BULLET_DAMAGE
    w: float = BULLET_W
    h: float = BULLET_H
    alive: bool = True


@dataclass
class Enemy:
    kind: str
    x: float
    y: float
    w: float
    h: float
    hp: int
    max_hp: int
    speed: float
    points: int
    contact_damage: int
    fire_interval: float
    fire_timer: float = 0.0
    age: float = 0.0
    base_y: float = 0.0
    hold_x: float = 0.0
    vy: float = 0.0
    phase: int = 1
    shot_toggle: int = 0
    alive: bool = True
    hit_flash: float = 0.0

    @property
    def is_boss(self) -> bool:
        return self.kind == "warden"

    @property
    def center(self) -> Tuple[float, float]:
        return (self.x + self.w / 2, self.y + self.h / 2)


@dataclass
class PowerUp:
    kind: str
    x: float
    y: float
    vx: float = 0.0
    vy: float = 0.0
    w: float = POWERUP_SIZE
    h: float = POWERUP_SIZE
    age: float = 0.0
    lifetime: float = POWERUP_LIFETIME
    alive: bool = True

    @property
    def blinking(self) -> bool:
        return (self.lifetime - self.age) < POWERUP_BLINK_TIME


@dataclass
class GameEvent:
    kind: str
    x: float = 0.0
    y: float = 0.0
    player: int = -1
    data: Dict[str, object] = field(default_factory=dict)


def clamp(v: float, lo: float, hi: float) -> float:
    return max(lo, min(hi, v))


def aabb(a, b) -> bool:
    """Strict rectangle overlap (touching edges do not count)."""
    return a.x < b.x + b.w and a.x + a.w > b.x and a.y < b.y + b.h and a.y + a.h > b.y


def center_distance(a, b) -> float:
    ax, ay = a.x + a.w / 2, a.y + a.h / 2
    bx, by = b.x + b.w / 2, b.y + b.h / 2
    return math.hypot(ax - bx, ay - by)
