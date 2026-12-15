from __future__ import annotations

import random

import pytest

from game.logic.enemies import make_enemy
from game.logic.waves import generate_wave, is_boss_wave
from game.settings import ENEMY_STATS, HEIGHT, PLAY_TOP


def plan(wave, seed=1, n=2):
    return generate_wave(wave, random.Random(seed), n)


def test_same_seed_same_plan():
    assert plan(7, 42) == plan(7, 42)


def test_wave1_all_skitters():
    assert all(s.kind == "skitter" for s in plan(1))


def test_boss_waves():
    for w in (5, 10):
        assert sum(1 for s in plan(w) if s.kind == "warden") == 1
        assert is_boss_wave(w)
    for w in (1, 2, 3, 4):
        assert not any(s.kind == "warden" for s in plan(w))
        assert not is_boss_wave(w)


def test_counts():
    for w in (1, 2, 4, 9, 11, 14):
        assert len(plan(w, n=2)) == min(4 + 2 * w, 28)
        assert len(plan(w, n=1)) == min(3 + w + w // 2, 20)


def test_times_and_y():
    for w in range(1, 16):
        p = plan(w)
        times = [s.time for s in p]
        assert times == sorted(times)
        for s in p:
            h = ENEMY_STATS[s.kind]["h"]
            assert PLAY_TOP <= s.y <= HEIGHT - h


def test_hp_scaling():
    assert make_enemy("skitter", 1, 0, 0).hp == 2
    assert make_enemy("skitter", 4, 0, 0).hp == 3
    assert make_enemy("warden", 5, 0, 0, 2).hp == 80
    assert make_enemy("warden", 10, 0, 0, 2).hp == 120
    solo = make_enemy("warden", 5, 0, 0, 1)
    assert solo.hp == 56 and solo.max_hp == 56


def test_lancer_setup():
    e = make_enemy("lancer", 3, 900, 100, rng=random.Random(3))
    assert e.fire_interval == pytest.approx(1.65)
    assert e.base_y == 100
