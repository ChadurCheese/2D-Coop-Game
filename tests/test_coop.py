from __future__ import annotations

from game.logic.coop import CoopWorld
from game.logic.entities import Bullet, InputState
from game.settings import (
    BLEED_OUT_TIME, FIRST_WAVE_DELAY, REVIVE_TIME, TEAM_LIVES, WAVE_CLEAR_BONUS,
)

DT = 1 / 60
IDLE = [InputState(), InputState()]


def run(w, seconds, inputs=IDLE):
    for _ in range(int(seconds / DT) + 1):
        w.update(DT, inputs)


def kinds(w):
    return [e.kind for e in w.drain_events()]


def enemy_bullet_on(p):
    return Bullet(x=p.x + 20, y=p.y + 20, vx=0, vy=0, owner=-1, w=8, h=8)


def down_player(w, i):
    p = w.players[i]
    p.hp = 1
    w.bullets.append(enemy_bullet_on(p))
    w.update(DT, IDLE)
    assert p.state == "downed"
    return p


def test_initial_state():
    w = CoopWorld(2, seed=1)
    assert w.state == "intermission" and w.wave == 0 and w.lives == TEAM_LIVES
    assert w.mode_key == "coop_2p" and CoopWorld(1).mode_key == "coop_1p"
    assert len(CoopWorld(1).players) == 1


def test_wave_one_starts():
    w = CoopWorld(2, seed=1)
    run(w, FIRST_WAVE_DELAY - 0.2)
    assert w.wave == 0
    run(w, 0.4)
    assert w.wave == 1 and w.state == "wave"
    assert "wave_start" in kinds(w)


def test_bullet_kills_skitter():
    w = CoopWorld(2, seed=1)
    e = w.spawn_enemy("skitter", 400, 200)
    e.hp = 1
    w.bullets.append(Bullet(x=e.x, y=e.y + 5, vx=0, vy=0, owner=0))
    w.update(DT, IDLE)
    assert w.score.score == 100 and w.score.kills[0] == 1
    assert "enemy_killed" in kinds(w)
    assert not w.enemies


def test_down_revive():
    w = CoopWorld(2, seed=1)
    p1 = down_player(w, 0)
    assert p1.down_timer > 0
    p2 = w.players[1]
    p2.x, p2.y = p1.x + 10, p1.y
    run(w, REVIVE_TIME + 0.2)
    assert p1.alive and p1.hp == p1.max_hp // 2
    assert "player_revived" in kinds(w)


def test_bleed_out_uses_life():
    w = CoopWorld(2, seed=1)
    p1 = down_player(w, 0)
    w.drain_events()
    run(w, BLEED_OUT_TIME + 0.2)
    assert p1.alive and w.lives == TEAM_LIVES - 1
    assert p1.hp == p1.max_hp
    assert "player_respawn" in kinds(w)


def test_game_over():
    w = CoopWorld(2, seed=1)
    w.lives = 0
    down_player(w, 0)
    p2 = w.players[1]
    p2.y = w.players[0].y + 300 if w.players[0].y < 200 else 60
    down_player(w, 1)
    assert w.is_over and w.state == "game_over"
    assert "game_over" in kinds(w)


def test_solo_instant_respawn():
    w = CoopWorld(1, seed=1)
    p = w.players[0]
    p.hp = 1
    w.bullets.append(enemy_bullet_on(p))
    w.update(DT, [InputState()])
    assert p.alive and w.lives == TEAM_LIVES - 1 and p.hp == p.max_hp
    w2 = CoopWorld(1, seed=1)
    w2.lives = 0
    w2.players[0].hp = 1
    w2.bullets.append(enemy_bullet_on(w2.players[0]))
    w2.update(DT, [InputState()])
    assert w2.is_over


def test_wave_clear_bonus():
    w = CoopWorld(2, seed=1)
    run(w, FIRST_WAVE_DELAY + 0.1)
    w.plan = []
    w.enemies = []
    before = w.score.score
    w.update(DT, IDLE)
    assert w.state == "intermission"
    assert w.score.score == before + WAVE_CLEAR_BONUS * 1
    assert "wave_clear" in kinds(w)


def test_contact_kills_enemy_and_hurts():
    w = CoopWorld(2, seed=1)
    p = w.players[0]
    w.spawn_enemy("rammer", p.x + 5, p.y + 5)
    w.update(DT, IDLE)
    assert p.hp == p.max_hp - 3
    assert not w.enemies and w.score.score == 0


def test_boss_spawns_on_wave_5():
    w = CoopWorld(2, seed=2)
    w.wave = 4
    w.state_timer = 0.0
    w.update(DT, IDLE)
    assert w.boss is not None
    assert "boss_spawn" in kinds(w)


def test_full_run_no_crash():
    w = CoopWorld(2, seed=5)
    fire = [InputState(fire=True, up=True), InputState(fire=True, down=True)]
    for _ in range(3000):
        w.update(DT, fire)
    w.drain_events()


def test_results_keys():
    r = CoopWorld(1, seed=1).results()
    assert set(r) == {"mode", "mode_key", "num_players", "score", "wave", "kills"}
    assert r["mode"] == "coop" and r["kills"] == [0]
