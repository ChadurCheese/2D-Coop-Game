from __future__ import annotations

import math

import pytest

from game.logic.combat import (
    apply_damage, damage_enemy, move_player, player_fire, reset_for_respawn, tick_player,
)
from game.logic.enemies import make_enemy
from game.logic.entities import Bullet, InputState, Player, aabb
from game.settings import (
    BULLET_SPEED, DASH_COOLDOWN, DASH_TIME, FIRE_COOLDOWN, HIT_FLASH_TIME, PLAYER_SPEED,
    RESPAWN_INVULN, TRIPLE_SPREAD_VY,
)

DT = 1 / 60


def make_player(**kw):
    d = dict(index=0, x=100.0, y=200.0, facing=1, max_hp=10,
             bounds=(0.0, 44.0, 500.0, 495.0), spawn=(100.0, 200.0))
    d.update(kw)
    return Player(**d)


def test_aabb():
    a = Bullet(0, 0, 0, 0, 0, w=10, h=10)
    assert aabb(a, Bullet(5, 5, 0, 0, 0, w=10, h=10))
    assert not aabb(a, Bullet(20, 0, 0, 0, 0, w=10, h=10))
    assert not aabb(a, Bullet(10, 0, 0, 0, 0, w=10, h=10))  # touching edge


def test_damage_outcomes():
    p = make_player(hp=3)
    assert apply_damage(p, 1, 0.5) == "damaged"
    assert p.hp == 2 and p.invuln == 0.5 and p.hit_flash == HIT_FLASH_TIME
    assert apply_damage(p, 1, 0.5) == "ignored"
    p.invuln = 0
    assert apply_damage(p, 5, 0.0) == "killed"
    assert p.hp == 0
    p.state = "downed"
    assert apply_damage(p, 1, 0.0) == "ignored"


def test_shield_blocks_without_consuming():
    p = make_player(shield=3.0)
    assert apply_damage(p, 2, 0.5) == "shielded"
    assert p.hp == p.max_hp and p.shield == 3.0


def test_damage_enemy():
    e = make_enemy("skitter", 1, 0, 100)
    assert not damage_enemy(e, 1)
    assert e.alive
    assert damage_enemy(e, 1)
    assert not e.alive and e.hp == 0


def test_fire_single_triple_rapid():
    p = make_player()
    bs = player_fire(p)
    assert len(bs) == 1 and bs[0].vx == BULLET_SPEED and bs[0].vy == 0
    assert p.fire_cooldown == FIRE_COOLDOWN
    p.triple = 5
    bs = player_fire(p)
    assert sorted(b.vy for b in bs) == [-TRIPLE_SPREAD_VY, 0, TRIPLE_SPREAD_VY]
    p.rapid = 5
    player_fire(p)
    assert p.fire_cooldown == pytest.approx(FIRE_COOLDOWN * 0.5)


def test_fire_left_facing():
    p = make_player(facing=-1)
    b = player_fire(p)[0]
    assert b.vx == -BULLET_SPEED and b.x < p.x


def test_move_clamped():
    p = make_player()
    for _ in range(300):
        move_player(p, InputState(left=True, up=True), DT)
    assert p.x == 0 and p.y == 44
    for _ in range(600):
        move_player(p, InputState(right=True, down=True), DT)
    assert p.x == 500 and p.y == 495


def test_diagonal_normalized():
    p = make_player(x=200, y=200)
    move_player(p, InputState(right=True, down=True), DT)
    dist = math.hypot(p.x - 200, p.y - 200)
    assert dist == pytest.approx(PLAYER_SPEED * DT)


def test_dash():
    p = make_player()
    assert move_player(p, InputState(dash=True), DT) is True
    assert p.dash_cooldown == DASH_COOLDOWN
    assert p.invuln >= DASH_TIME
    assert p.x > 100 + PLAYER_SPEED * DT
    # cannot restart while cooling down
    for _ in range(30):
        started = move_player(p, InputState(dash=True), DT)
        tick_player(p, DT)
        assert started is False
    assert p.dash_cooldown > 0


def test_tick_floors_at_zero():
    p = make_player(fire_cooldown=0.01, shield=0.01)
    tick_player(p, 1.0)
    assert p.fire_cooldown == 0 and p.shield == 0


def test_respawn():
    p = make_player(hp=0, state="downed", x=5, y=5, triple=3)
    reset_for_respawn(p)
    assert p.state == "alive" and p.hp == p.max_hp and (p.x, p.y) == p.spawn
    assert p.triple == 0 and p.invuln == RESPAWN_INVULN
