from __future__ import annotations

from game.highscore import get_high_score, load_scores, submit_score


def test_missing_and_corrupt(tmp_path):
    p = tmp_path / "hs.json"
    assert load_scores(p) == {}
    p.write_text("not json{")
    assert load_scores(p) == {}
    p.write_text("[1,2]")
    assert load_scores(p) == {}
    assert get_high_score("coop_2p", p) == 0


def test_submit(tmp_path):
    p = tmp_path / "hs.json"
    assert submit_score("coop_2p", 500, p) == (500, True)
    assert submit_score("coop_2p", 300, p) == (500, False)
    assert submit_score("coop_2p", 500, p) == (500, False)
    assert submit_score("coop_2p", 900, p) == (900, True)
    assert get_high_score("coop_2p", p) == 900
    assert get_high_score("coop_1p", p) == 0
