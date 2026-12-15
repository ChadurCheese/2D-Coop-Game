"""Enemy construction and behaviour."""
from __future__ import annotations

import math
import random
from typing import List, Optional, Sequence, Tuple

from game.logic.entities import Bullet, Enemy, Player, clamp
from game.settings import (
    BOSS_BULLET_SPEED,
    BOSS_EVERY,
    ENEMY_BULLET_DAMAGE,
    ENEMY_BULLET_SIZE,
    ENEMY_BULLET_SPEED,
    ENEMY_STATS,
    HEIGHT,
    PLAY_TOP,
    RAMMER_WINDUP,
    WIDTH,
)


def make_enemy(kind: str, wave: int, x: float, y: float, num_players: int = 2,
               rng: Optional[random.Random] = None) -> Enemy:
    if kind not in ENEMY_STATS:
        raise ValueError("unknown enemy kind: %r" % (kind,))
    if rng is None:
        rng = random.Random()
    s = ENEMY_STATS[kind]
    if kind == "warden":
        hp = s["hp"] + 40 * (wave // BOSS_EVERY - 1)
        if num_players == 1:
            hp = int(round(hp * 0.7))
    else:
        hp = s["hp"] + (wave - 1) // 3
    fire_interval = s["fire_interval"]
    if kind == "lancer":
        fire_interval = max(0.9, fire_interval - 0.05 * wave)
    e = Enemy(kind=kind, x=x, y=y, w=s["w"], h=s["h"], hp=hp, max_hp=hp,
              speed=s["speed"], points=s["points"], contact_damage=s["contact"],
              fire_interval=fire_interval)
    e.base_y = y
    if kind == "lancer":
        e.fire_timer = fire_interval * rng.uniform(0.3, 1.0)
        e.hold_x = rng.uniform(WIDTH * 0.65, WIDTH - 80)
    elif kind == "warden":
        e.hold_x = WIDTH - e.w - 40
        e.fire_timer = fire_interval
    return e


def _target(e: Enemy, players: Sequence[Player]) -> Tuple[float, float]:
    cx, cy = e.center
    best = None
    best_d = 0.0
    for p in players:
        if not p.alive:
            continue
        px, py = p.center
        d = math.hypot(px - cx, py - cy)
        if best is None or d < best_d:
            best, best_d = (px, py), d
    if best is None:
        return (cx - 1000.0, cy)
    return best


def _bullet_at(e: Enemy, angle_deg: float, speed: float) -> Bullet:
    """Bullet from the enemy's left-center, direction given in degrees (180 = left)."""
    a = math.radians(angle_deg)
    cx = e.x
    cy = e.y + e.h / 2
    half = ENEMY_BULLET_SIZE / 2
    return Bullet(x=cx - half, y=cy - half, vx=math.cos(a) * speed, vy=math.sin(a) * speed,
                  owner=-1, damage=ENEMY_BULLET_DAMAGE, w=ENEMY_BULLET_SIZE, h=ENEMY_BULLET_SIZE)


def _aim_angle(e: Enemy, target: Tuple[float, float]) -> float:
    return math.degrees(math.atan2(target[1] - (e.y + e.h / 2), target[0] - e.x))


def update_enemy(e: Enemy, dt: float, players: Sequence[Player], rng: random.Random) -> List[Bullet]:
    out: List[Bullet] = []
    e.age += dt
    e.hit_flash = max(0.0, e.hit_flash - dt)
    y_min = PLAY_TOP
    y_max = HEIGHT - e.h

    if e.kind == "skitter":
        e.x -= e.speed * dt
        e.y = clamp(e.base_y + 40 * math.sin(e.age * 3), y_min, y_max)

    elif e.kind == "lancer":
        if e.x > e.hold_x:
            e.x = max(e.hold_x, e.x - e.speed * dt)
        else:
            if e.vy == 0.0:
                e.vy = e.speed * 0.6
            e.y += e.vy * dt
            if e.y <= y_min:
                e.y = y_min
                e.vy = abs(e.vy)
            elif e.y >= y_max:
                e.y = y_max
                e.vy = -abs(e.vy)
            e.fire_timer -= dt
            if e.fire_timer <= 0:
                out.append(_bullet_at(e, _aim_angle(e, _target(e, players)), ENEMY_BULLET_SPEED))
                e.fire_timer = e.fire_interval

    elif e.kind == "rammer":
        if e.age < RAMMER_WINDUP:
            e.x -= e.speed * 0.25 * dt
        else:
            e.x -= e.speed * dt
            ty = _target(e, players)[1]
            diff = ty - (e.y + e.h / 2)
            max_vy = e.speed * 0.8
            e.vy = clamp(diff * 4.0, -max_vy, max_vy)
            e.y = clamp(e.y + e.vy * dt, y_min, y_max)

    elif e.kind == "warden":
        if e.phase == 1 and e.hp <= e.max_hp / 2:
            e.phase = 2
            e.fire_interval = 0.75
        if e.x > e.hold_x:
            e.x = max(e.hold_x, e.x - e.speed * dt)
        else:
            e.y = clamp(e.base_y + 120 * math.sin(e.age * 0.8), y_min, y_max)
            e.fire_timer -= dt
            if e.fire_timer <= 0:
                e.fire_timer = e.fire_interval
                if e.phase == 1:
                    for off in (-24, -12, 0, 12, 24):
                        out.append(_bullet_at(e, 180 + off, BOSS_BULLET_SPEED))
                else:
                    if e.shot_toggle % 2 == 0:
                        for i in range(7):
                            off = -36 + i * 12
                            out.append(_bullet_at(e, 180 + off, BOSS_BULLET_SPEED))
                    else:
                        aim = _aim_angle(e, _target(e, players))
                        for off in (-8, 0, 8):
                            out.append(_bullet_at(e, aim + off, BOSS_BULLET_SPEED))
                    e.shot_toggle += 1
    return out
