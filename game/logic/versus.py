"""Two-player (or player vs CPU) versus simulation, best of N rounds."""
from __future__ import annotations

import random
from typing import List, Optional, Sequence, Tuple

from game.logic.combat import (
    apply_damage,
    apply_powerup,
    move_player,
    player_fire,
    reset_for_respawn,
    tick_player,
)
from game.logic.entities import Bullet, GameEvent, InputState, Player, PowerUp, aabb
from game.logic.scoring import MatchScore
from game.settings import (
    HEIGHT,
    PLAYER_MAX_HP_VERSUS,
    PLAY_TOP,
    POWERUP_KINDS,
    POWERUP_SIZE,
    ROUND_COUNTDOWN,
    ROUND_OVER_TIME,
    SHIP_H,
    SHIP_W,
    VERSUS_HIT_INVULN,
    VERSUS_POWERUP_INTERVAL,
    WALL_W,
    WIDTH,
)


class VersusWorld:
    def __init__(self, vs_cpu: bool = False, seed: Optional[int] = None) -> None:
        self.vs_cpu = vs_cpu
        self.rng = random.Random(seed)
        mid_y = float((PLAY_TOP + HEIGHT) / 2 - SHIP_H / 2)
        half = WIDTH / 2
        s1 = (100.0, mid_y)
        s2 = (float(WIDTH - 100 - SHIP_W), mid_y)
        b1 = (0.0, float(PLAY_TOP), half - WALL_W / 2 - SHIP_W, float(HEIGHT - SHIP_H))
        b2 = (half + WALL_W / 2, float(PLAY_TOP), float(WIDTH - SHIP_W), float(HEIGHT - SHIP_H))
        self.players: List[Player] = [
            Player(index=0, x=s1[0], y=s1[1], facing=1, max_hp=PLAYER_MAX_HP_VERSUS, bounds=b1, spawn=s1),
            Player(index=1, x=s2[0], y=s2[1], facing=-1, max_hp=PLAYER_MAX_HP_VERSUS, bounds=b2, spawn=s2),
        ]
        self.bullets: List[Bullet] = []
        self.powerups: List[PowerUp] = []
        self.wall: Tuple[float, float, float, float] = (
            half - WALL_W / 2, float(PLAY_TOP), float(WALL_W), float(HEIGHT - PLAY_TOP))
        self.match = MatchScore()
        self.state = "countdown"
        self.state_timer = ROUND_COUNTDOWN
        self.round_winner: Optional[int] = None
        self.powerup_timer = VERSUS_POWERUP_INTERVAL
        self._events: List[GameEvent] = []
        self._emit("round_start", round=self.match.round_number)

    # ------------------------------------------------------------------ props
    @property
    def round_number(self) -> int:
        return self.match.round_number

    @property
    def round_wins(self) -> List[int]:
        return self.match.wins

    @property
    def is_over(self) -> bool:
        return self.state == "match_over"

    @property
    def match_winner(self) -> Optional[int]:
        return self.match.match_winner

    # ------------------------------------------------------------------ api
    def drain_events(self) -> List[GameEvent]:
        ev = self._events
        self._events = []
        return ev

    def _emit(self, _kind: str, x: float = 0.0, y: float = 0.0, player: int = -1, **data: object) -> None:
        self._events.append(GameEvent(kind=_kind, x=x, y=y, player=player, data=dict(data)))

    def results(self) -> dict:
        winner = self.match.match_winner
        return {
            "mode": "versus",
            "vs_cpu": self.vs_cpu,
            "winner": winner if winner is not None else -1,
            "round_wins": list(self.match.wins),
            "rounds_played": self.match.round_number - 1,
        }

    # ------------------------------------------------------------------ update
    def update(self, dt: float, inputs: Sequence[InputState]) -> None:
        ins = [inputs[i] if i < len(inputs) else InputState() for i in range(2)]
        if self.vs_cpu:
            ins[1] = versus_ai_input(self, 1)

        if self.state == "countdown":
            self.state_timer -= dt
            if self.state_timer <= 0:
                self.state = "fight"
                self.state_timer = 0.0
                self.powerup_timer = VERSUS_POWERUP_INTERVAL
        elif self.state == "fight":
            self._fight(dt, ins)
        elif self.state == "round_over":
            self.state_timer -= dt
            if self.state_timer <= 0:
                self._finish_round_over()

    def _fight(self, dt: float, ins: Sequence[InputState]) -> None:
        for p in self.players:
            inp = ins[p.index]
            tick_player(p, dt)
            if not p.alive:
                continue
            if move_player(p, inp, dt):
                cx, cy = p.center
                self._emit("dash", cx, cy, p.index)
            if inp.fire and p.fire_cooldown <= 0:
                new = player_fire(p)
                self.bullets.extend(new)
                b = new[0]
                self._emit("shot", b.x, b.y + b.h / 2, p.index)

        for b in self.bullets:
            b.x += b.vx * dt
            b.y += b.vy * dt
            if b.x + b.w < 0 or b.x > WIDTH or b.y + b.h < PLAY_TOP or b.y > HEIGHT:
                b.alive = False

        self._update_powerups(dt)

        for b in self.bullets:
            if not b.alive or b.owner not in (0, 1):
                continue
            target = self.players[1 - b.owner]
            if not target.alive or not aabb(b, target):
                continue
            res = apply_damage(target, b.damage, VERSUS_HIT_INVULN)
            if res == "ignored":
                continue
            b.alive = False
            cx, cy = target.center
            self._emit("player_hit", cx, cy, target.index, shielded=(res == "shielded"))
        self.bullets = [b for b in self.bullets if b.alive]

        for pu in self.powerups:
            if not pu.alive:
                continue
            for p in self.players:
                if p.alive and aabb(pu, p):
                    apply_powerup(p, pu.kind)
                    pu.alive = False
                    self._emit("powerup_pickup", pu.x + pu.w / 2, pu.y + pu.h / 2, p.index, kind=pu.kind)
                    break
        self.powerups = [pu for pu in self.powerups if pu.alive]

        self._check_round_end()

    def _update_powerups(self, dt: float) -> None:
        for pu in self.powerups:
            pu.age += dt
            if pu.age >= pu.lifetime:
                pu.alive = False
        self.powerups = [pu for pu in self.powerups if pu.alive]
        self.powerup_timer -= dt
        if self.powerup_timer <= 0:
            self.powerup_timer = VERSUS_POWERUP_INTERVAL
            if not self.powerups:
                kind = self.rng.choice(POWERUP_KINDS)
                x1 = self.rng.uniform(60, WIDTH / 2 - 120)
                y = self.rng.uniform(PLAY_TOP + 20, HEIGHT - POWERUP_SIZE - 20)
                x2 = WIDTH - x1 - POWERUP_SIZE
                self.powerups.append(PowerUp(kind=kind, x=x1, y=y))
                self.powerups.append(PowerUp(kind=kind, x=x2, y=y))
                self._emit("powerup_spawn", x1 + POWERUP_SIZE / 2, y + POWERUP_SIZE / 2, kind=kind)
                self._emit("powerup_spawn", x2 + POWERUP_SIZE / 2, y + POWERUP_SIZE / 2, kind=kind)

    def _check_round_end(self) -> None:
        dead = [p for p in self.players if p.hp <= 0]
        if not dead:
            return
        for p in dead:
            p.state = "dead"
            cx, cy = p.center
            self._emit("player_dead", cx, cy, p.index)
        if len(dead) == 2:
            winner: Optional[int] = None
        else:
            winner = 1 - dead[0].index
        rnd = self.match.round_number
        self.match.record_round(winner)
        self.round_winner = winner
        self._emit("round_over", player=winner if winner is not None else -1, round=rnd)
        self.bullets = []
        self.powerups = []
        self.state = "round_over"
        self.state_timer = ROUND_OVER_TIME

    def _finish_round_over(self) -> None:
        if self.match.is_over:
            self.state = "match_over"
            self.state_timer = 0.0
            self._emit("match_over", player=self.match.match_winner if self.match.match_winner is not None else -1)
            return
        for p in self.players:
            reset_for_respawn(p)
            p.invuln = 0.0
        self.round_winner = None
        self.bullets = []
        self.powerups = []
        self._emit("round_start", round=self.match.round_number)
        self.state = "countdown"
        self.state_timer = ROUND_COUNTDOWN


def versus_ai_input(world: VersusWorld, index: int) -> InputState:
    """Simple CPU pilot. Pure apart from drawing randomness from world.rng."""
    me = world.players[index]
    foe = world.players[1 - index]
    inp = InputState()
    if not me.alive or world.state != "fight":
        return inp

    mx, my = me.center

    # 1. dodge incoming bullets
    threat: Optional[Bullet] = None
    threat_gap = 1e9
    for b in world.bullets:
        if b.owner == index or not b.alive:
            continue
        bx = b.x + b.w / 2
        by = b.y + b.h / 2
        heading_to_me = (b.vx > 0 and bx < mx) or (b.vx < 0 and bx > mx)
        gap = abs(bx - mx)
        if heading_to_me and gap < 220 and me.y - 10 <= by <= me.y + me.h + 10 and gap < threat_gap:
            threat, threat_gap = b, gap
    if threat is not None:
        by = threat.y + threat.h / 2
        go_down = by < my
        if go_down and me.y >= me.bounds[3] - 2:
            go_down = False
        elif not go_down and me.y <= me.bounds[1] + 2:
            go_down = True
        inp.down = go_down
        inp.up = not go_down
        if threat_gap < 90 and me.dash_cooldown <= 0:
            inp.dash = True
    else:
        # 2. power-up on my side
        target_pu: Optional[PowerUp] = None
        best = 1e9
        for pu in world.powerups:
            pcx = pu.x + pu.w / 2
            on_my_side = pcx > WIDTH / 2 if index == 1 else pcx < WIDTH / 2
            if on_my_side:
                d = abs(pcx - mx) + abs(pu.y + pu.h / 2 - my)
                if d < best:
                    best, target_pu = d, pu
        if target_pu is not None:
            tx = target_pu.x + target_pu.w / 2
            ty = target_pu.y + target_pu.h / 2
            if ty < my - 12:
                inp.up = True
            elif ty > my + 12:
                inp.down = True
            if tx < mx - 12:
                inp.left = True
            elif tx > mx + 12:
                inp.right = True
        else:
            # 3. track the opponent vertically, hold a lane horizontally
            fy = foe.center[1]
            if fy < my - 12:
                inp.up = True
            elif fy > my + 12:
                inp.down = True
            edge_dist = (WIDTH - (me.x + me.w)) if index == 1 else me.x
            if edge_dist < 120:
                inp.left, inp.right = (index == 1), (index == 0)
            elif edge_dist > 200:
                inp.left, inp.right = (index == 0), (index == 1)

    # 4. fire when roughly lined up
    if foe.alive and abs(foe.center[1] - my) < 40:
        inp.fire = True

    # 5. jitter
    if world.rng.random() < 0.10:
        choice = world.rng.randrange(3)
        inp.up = choice == 0
        inp.down = choice == 1
        if choice == 2:
            inp.up = inp.down = False
    return inp
