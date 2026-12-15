"""Player movement, firing, damage and power-up effects."""
from __future__ import annotations

import math
from typing import List

from game.logic.entities import Bullet, Enemy, InputState, Player, clamp
from game.settings import (
    BULLET_H,
    BULLET_SPEED,
    BULLET_W,
    DASH_COOLDOWN,
    DASH_SPEED,
    DASH_TIME,
    FIRE_COOLDOWN,
    HEAL_AMOUNT,
    HIT_FLASH_TIME,
    PLAYER_SPEED,
    POWERUP_DURATION,
    RAPID_COOLDOWN_MULT,
    RESPAWN_INVULN,
    TRIPLE_SPREAD_VY,
)


def tick_player(p: Player, dt: float) -> None:
    p.fire_cooldown = max(0.0, p.fire_cooldown - dt)
    p.dash_cooldown = max(0.0, p.dash_cooldown - dt)
    p.invuln = max(0.0, p.invuln - dt)
    p.hit_flash = max(0.0, p.hit_flash - dt)
    p.shield = max(0.0, p.shield - dt)
    p.triple = max(0.0, p.triple - dt)
    p.rapid = max(0.0, p.rapid - dt)


def move_player(p: Player, inp: InputState, dt: float) -> bool:
    dash_started = False
    dx = (1 if inp.right else 0) - (1 if inp.left else 0)
    dy = (1 if inp.down else 0) - (1 if inp.up else 0)
    if dx != 0 and dy != 0:
        dx *= math.sqrt(0.5)
        dy *= math.sqrt(0.5)

    if p.dash_time <= 0 and inp.dash and p.dash_cooldown <= 0:
        if dx != 0 or dy != 0:
            p.dash_dir = (float(dx), float(dy))
        else:
            p.dash_dir = (float(p.facing), 0.0)
        p.dash_time = DASH_TIME
        p.dash_cooldown = DASH_COOLDOWN
        p.invuln = max(p.invuln, DASH_TIME)
        dash_started = True

    if p.dash_time > 0:
        p.x += p.dash_dir[0] * DASH_SPEED * dt
        p.y += p.dash_dir[1] * DASH_SPEED * dt
        p.dash_time = max(0.0, p.dash_time - dt)
    else:
        p.x += dx * PLAYER_SPEED * dt
        p.y += dy * PLAYER_SPEED * dt

    min_x, min_y, max_x, max_y = p.bounds
    p.x = clamp(p.x, min_x, max_x)
    p.y = clamp(p.y, min_y, max_y)
    return dash_started


def player_fire(p: Player) -> List[Bullet]:
    cooldown = FIRE_COOLDOWN
    if p.rapid > 0:
        cooldown *= RAPID_COOLDOWN_MULT
    p.fire_cooldown = cooldown
    x = p.x + p.w if p.facing > 0 else p.x - BULLET_W
    y = p.y + p.h / 2 - BULLET_H / 2
    vx = p.facing * BULLET_SPEED
    vys = (-TRIPLE_SPREAD_VY, 0.0, TRIPLE_SPREAD_VY) if p.triple > 0 else (0.0,)
    return [Bullet(x=x, y=y, vx=vx, vy=vy, owner=p.index) for vy in vys]


def apply_damage(p: Player, amount: int, invuln_after: float) -> str:
    if not p.alive or p.invuln > 0:
        return "ignored"
    if p.shield > 0:
        return "shielded"
    p.hp -= amount
    p.hit_flash = HIT_FLASH_TIME
    p.invuln = invuln_after
    if p.hp <= 0:
        p.hp = 0
        return "killed"
    return "damaged"


def damage_enemy(e: Enemy, amount: int) -> bool:
    e.hp -= amount
    if e.hp <= 0:
        e.hp = 0
        e.alive = False
        return True
    return False


def apply_powerup(p: Player, kind: str) -> None:
    if kind == "heal":
        p.hp = min(p.max_hp, p.hp + HEAL_AMOUNT)
    elif kind in POWERUP_DURATION:
        setattr(p, kind, POWERUP_DURATION[kind])
    else:
        raise ValueError("unknown power-up kind: %r" % (kind,))


def reset_for_respawn(p: Player) -> None:
    p.x, p.y = p.spawn
    p.hp = p.max_hp
    p.state = "alive"
    p.fire_cooldown = 0.0
    p.dash_cooldown = 0.0
    p.dash_time = 0.0
    p.hit_flash = 0.0
    p.shield = 0.0
    p.triple = 0.0
    p.rapid = 0.0
    p.down_timer = 0.0
    p.revive_progress = 0.0
    p.invuln = RESPAWN_INVULN
