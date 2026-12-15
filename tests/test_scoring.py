from __future__ import annotations

from game.logic.scoring import MatchScore, ScoreKeeper


def test_multiplier_progression():
    s = ScoreKeeper(2)
    for _ in range(5):
        assert s.add_kill(100, 0) == 100
    assert s.multiplier == 2
    assert s.add_kill(100, 1) == 200
    assert s.kills == [5, 1]


def test_multiplier_cap():
    s = ScoreKeeper(1)
    for _ in range(100):
        s.add_kill(10, 0)
    assert s.multiplier == 4


def test_reset_on_timeout_and_break():
    s = ScoreKeeper(1)
    for _ in range(5):
        s.add_kill(10, 0)
    s.update(1.0)
    assert s.multiplier == 2
    s.update(1.5)
    assert s.multiplier == 1 and s.combo == 0
    for _ in range(5):
        s.add_kill(10, 0)
    s.break_combo()
    assert s.multiplier == 1 and s.combo == 0


def test_bonus_ignores_multiplier():
    s = ScoreKeeper(1)
    for _ in range(10):
        s.add_kill(10, 0)
    before = s.score
    s.add_bonus(250)
    assert s.score == before + 250


def test_unknown_killer_not_counted():
    s = ScoreKeeper(2)
    s.add_kill(10, -1)
    assert s.kills == [0, 0] and s.score == 10


def test_match_score():
    m = MatchScore()
    m.record_round(None)
    assert m.wins == [0, 0] and m.round_number == 2 and not m.is_over
    m.record_round(1)
    assert m.match_winner is None
    m.record_round(0)
    m.record_round(1)
    assert m.is_over and m.match_winner == 1
