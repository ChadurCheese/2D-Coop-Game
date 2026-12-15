from __future__ import annotations

from game.logic.entities import Bullet, InputState
from game.logic.versus import VersusWorld, versus_ai_input
from game.settings import ROUND_COUNTDOWN, ROUND_OVER_TIME

DT = 1 / 60
IDLE = [InputState(), InputState()]


def run(w, seconds, inputs=IDLE):
    for _ in range(int(seconds / DT) + 1):
        w.update(DT, inputs)


def start_fight(w):
    run(w, ROUND_COUNTDOWN + 0.1)
    assert w.state == "fight"
    w.drain_events()


def aimed_bullet(owner, target):
    return Bullet(x=target.x + 10, y=target.y + 10, vx=0, vy=0, owner=owner, w=8, h=8)


def test_countdown_blocks_fire():
    w = VersusWorld(seed=1)
    assert w.state == "countdown"
    w.update(DT, [InputState(fire=True), InputState(fire=True)])
    assert not w.bullets
    assert any(e.kind == "round_start" for e in w.drain_events())


def test_round_win():
    w = VersusWorld(seed=1)
    start_fight(w)
    w.players[1].hp = 1
    w.bullets.append(aimed_bullet(0, w.players[1]))
    w.update(DT, IDLE)
    assert w.state == "round_over" and w.round_wins == [1, 0]
    ev = w.drain_events()
    assert any(e.kind == "round_over" and e.player == 0 for e in ev)


def test_match_over():
    w = VersusWorld(seed=1)
    for expected in (1, 2):
        start_fight(w)
        w.players[1].hp = 1
        w.bullets.append(aimed_bullet(0, w.players[1]))
        w.update(DT, IDLE)
        assert w.round_wins[0] == expected
        run(w, ROUND_OVER_TIME + 0.1)
    assert w.is_over and w.match_winner == 0
    r = w.results()
    assert r["winner"] == 0 and r["round_wins"] == [2, 0] and r["rounds_played"] == 2
    assert any(e.kind == "match_over" for e in w.drain_events())


def test_next_round_resets():
    w = VersusWorld(seed=1)
    start_fight(w)
    w.players[1].hp = 1
    w.bullets.append(aimed_bullet(0, w.players[1]))
    w.update(DT, IDLE)
    run(w, ROUND_OVER_TIME + 0.1)
    assert w.state == "countdown" and w.round_number == 2
    assert all(p.alive and p.hp == p.max_hp and p.invuln == 0 for p in w.players)


def test_double_ko_draw():
    w = VersusWorld(seed=1)
    start_fight(w)
    for i in (0, 1):
        w.players[i].hp = 1
        w.bullets.append(aimed_bullet(1 - i, w.players[i]))
    w.update(DT, IDLE)
    assert w.state == "round_over" and w.round_winner is None
    assert w.round_wins == [0, 0] and w.round_number == 2


def test_ai_returns_input_state():
    w = VersusWorld(vs_cpu=True, seed=3)
    start_fight(w)
    assert isinstance(versus_ai_input(w, 1), InputState)


def test_bullets_cross_wall():
    w = VersusWorld(seed=1)
    start_fight(w)
    p0, p1 = w.players
    p1.y = p0.y
    run(w, 1.5, [InputState(fire=True), InputState()])
    assert p1.hp < p1.max_hp


def test_vs_cpu_long_run():
    w = VersusWorld(vs_cpu=True, seed=7)
    ins = [InputState(fire=True, up=True), InputState()]
    for i in range(1800):
        if i % 90 == 0:
            ins = [InputState(fire=True, up=(i // 90) % 2 == 0, down=(i // 90) % 2 == 1), InputState()]
        w.update(DT, ins)
    w.drain_events()
