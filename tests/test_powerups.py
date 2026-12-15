from __future__ import annotations

import pytest

from game.logic.combat import apply_powerup
from game.logic.coop import CoopWorld
from game.logic.entities import InputState, PowerUp
from game.settings import HEAL_AMOUNT, POWERUP_DURATION
from tests.test_combat import make_player


@pytest.mark.parametrize("kind", ["shield", "triple", "rapid"])
def test_timed_effects(kind):
    p = make_player()
    apply_powerup(p, kind)
    assert getattr(p, kind) == POWERUP_DURATION[kind]


def test_heal_and_cap():
    p = make_player(hp=3)
    apply_powerup(p, "heal")
    assert p.hp == 3 + HEAL_AMOUNT
    p.hp = p.max_hp - 1
    apply_powerup(p, "heal")
    assert p.hp == p.max_hp


def test_timers_refresh_not_stack():
    p = make_player()
    apply_powerup(p, "rapid")
    p.rapid = 2.0
    apply_powerup(p, "rapid")
    assert p.rapid == POWERUP_DURATION["rapid"]


def test_unknown_kind():
    with pytest.raises(ValueError):
        apply_powerup(make_player(), "bogus")


def test_coop_pickup():
    w = CoopWorld(2, seed=1)
    p1 = w.players[0]
    w.powerups.append(PowerUp(kind="shield", x=p1.x + 10, y=p1.y + 10))
    w.update(1 / 60, [InputState(), InputState()])
    assert p1.shield > 0
    assert not w.powerups
    ev = w.drain_events()
    assert any(e.kind == "powerup_pickup" and e.player == 0 and e.data["kind"] == "shield" for e in ev)
