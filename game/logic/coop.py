"""Co-op wave survival simulation (1 or 2 players)."""
from __future__ import annotations

import random
from typing import List, Optional, Sequence

from game.logic.combat import (
    apply_damage,
    apply_powerup,
    damage_enemy,
    move_player,
    player_fire,
    reset_for_respawn,
    tick_player,
)
from game.logic.enemies import make_enemy, update_enemy
from game.logic.entities import (
    Bullet,
    Enemy,
    GameEvent,
    InputState,
    Player,
    PowerUp,
    aabb,
    center_distance,
)
from game.logic.scoring import ScoreKeeper
from game.logic.waves import SpawnEntry, generate_wave, is_boss_wave
from game.settings import (
    BLEED_OUT_TIME,
    BOSS_EVERY,
    COOP_DROP_CHANCE,
    COOP_HIT_INVULN,
    COOP_PLAYER_MAX_X,
    FIRST_WAVE_DELAY,
    HEIGHT,
    HIT_FLASH_TIME,
    INTERMISSION_TIME,
    PLAY_TOP,
    PLAYER_MAX_HP_COOP,
    POWERUP_DRIFT_SPEED,
    POWERUP_KINDS,
    POWERUP_SIZE,
    REVIVE_RADIUS,
    REVIVE_TIME,
    RESPAWN_INVULN,
    SHIP_H,
    SHIP_W,
    TEAM_LIVES,
    WAVE_CLEAR_BONUS,
    WIDTH,
)


class CoopWorld:
    def __init__(self, num_players: int = 2, seed: Optional[int] = None) -> None:
        self.num_players = 2 if num_players >= 2 else 1
        self.rng = random.Random(seed)
        bounds = (0.0, float(PLAY_TOP), float(COOP_PLAYER_MAX_X - SHIP_W), float(HEIGHT - SHIP_H))
        if self.num_players == 2:
            spawns = [(80.0, float(PLAY_TOP + 110)), (80.0, float(HEIGHT - 110 - SHIP_H))]
        else:
            spawns = [(80.0, (PLAY_TOP + HEIGHT) / 2 - SHIP_H / 2)]
        self.players: List[Player] = [
            Player(index=i, x=sp[0], y=sp[1], facing=1, max_hp=PLAYER_MAX_HP_COOP,
                   bounds=bounds, spawn=sp)
            for i, sp in enumerate(spawns)
        ]
        self.enemies: List[Enemy] = []
        self.bullets: List[Bullet] = []
        self.powerups: List[PowerUp] = []
        self.wave = 0
        self.state = "intermission"
        self.state_timer = FIRST_WAVE_DELAY
        self.lives = TEAM_LIVES
        self.score = ScoreKeeper(self.num_players)
        self.plan: List[SpawnEntry] = []
        self.spawn_clock = 0.0
        self._events: List[GameEvent] = []

    # ------------------------------------------------------------------ props
    @property
    def mode_key(self) -> str:
        return "coop_2p" if self.num_players == 2 else "coop_1p"

    @property
    def is_over(self) -> bool:
        return self.state == "game_over"

    @property
    def boss(self) -> Optional[Enemy]:
        for e in self.enemies:
            if e.alive and e.is_boss:
                return e
        return None

    # ------------------------------------------------------------------ api
    def drain_events(self) -> List[GameEvent]:
        ev = self._events
        self._events = []
        return ev

    def _emit(self, _kind: str, x: float = 0.0, y: float = 0.0, player: int = -1, **data: object) -> None:
        self._events.append(GameEvent(kind=_kind, x=x, y=y, player=player, data=dict(data)))

    def spawn_enemy(self, kind: str, x: float, y: float) -> Enemy:
        wave = max(self.wave, 1)
        if kind == "warden":
            wave = max(wave, BOSS_EVERY)
        e = make_enemy(kind, wave, x, y, self.num_players, self.rng)
        self.enemies.append(e)
        return e

    def results(self) -> dict:
        return {
            "mode": "coop",
            "mode_key": self.mode_key,
            "num_players": self.num_players,
            "score": self.score.score,
            "wave": self.wave,
            "kills": list(self.score.kills),
        }

    # ------------------------------------------------------------------ update
    def update(self, dt: float, inputs: Sequence[InputState]) -> None:
        if self.is_over:
            return
        self.score.update(dt)

        self._update_players(dt, inputs)
        self._update_downed(dt)
        self._update_director(dt)
        self._update_enemies(dt)
        self._move_objects(dt)
        self._collisions()
        self.bullets = [b for b in self.bullets if b.alive]
        self.enemies = [e for e in self.enemies if e.alive]
        self.powerups = [p for p in self.powerups if p.alive]
        self._check_all_down()
        self._check_wave_clear()

    # 3
    def _update_players(self, dt: float, inputs: Sequence[InputState]) -> None:
        for p in self.players:
            inp = inputs[p.index] if p.index < len(inputs) else InputState()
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

    # 4
    def _update_downed(self, dt: float) -> None:
        for p in self.players:
            if p.state != "downed":
                continue
            cx, cy = p.center
            helped = any(o is not p and o.alive and center_distance(o, p) <= REVIVE_RADIUS
                         for o in self.players)
            if helped:
                p.revive_progress += dt
            else:
                p.revive_progress = max(0.0, p.revive_progress - dt)
                p.down_timer -= dt
            if p.revive_progress >= REVIVE_TIME:
                p.state = "alive"
                p.hp = max(1, p.max_hp // 2)
                p.invuln = RESPAWN_INVULN
                p.revive_progress = 0.0
                p.down_timer = 0.0
                self._emit("player_revived", cx, cy, p.index)
            elif p.down_timer <= 0:
                if self.lives > 0:
                    self.lives -= 1
                    reset_for_respawn(p)
                    rx, ry = p.center
                    self._emit("player_respawn", rx, ry, p.index)
                else:
                    p.state = "dead"
                    p.revive_progress = 0.0
                    self._emit("player_dead", cx, cy, p.index)

    # 5
    def _update_director(self, dt: float) -> None:
        if self.state == "intermission":
            self.state_timer -= dt
            if self.state_timer <= 0:
                self.wave += 1
                self.plan = generate_wave(self.wave, self.rng, self.num_players)
                self.spawn_clock = 0.0
                self.state = "wave"
                self._emit("wave_start", wave=self.wave, boss=is_boss_wave(self.wave))
                self._spawn_due()
        elif self.state == "wave":
            self.spawn_clock += dt
            self._spawn_due()

    def _spawn_due(self) -> None:
        while self.plan and self.plan[0].time <= self.spawn_clock:
            entry = self.plan.pop(0)
            e = self.spawn_enemy(entry.kind, WIDTH + 10, entry.y)
            if e.is_boss:
                cx, cy = e.center
                self._emit("boss_spawn", cx, cy)

    # 6
    def _update_enemies(self, dt: float) -> None:
        for e in list(self.enemies):
            if not e.alive:
                continue
            phase_before = e.phase
            new = update_enemy(e, dt, self.players, self.rng)
            if new:
                self.bullets.extend(new)
                self._emit("shot", new[0].x, new[0].y, -1)
            if e.phase != phase_before and e.is_boss:
                cx, cy = e.center
                self._emit("boss_phase", cx, cy, phase=e.phase)

    # 7
    def _move_objects(self, dt: float) -> None:
        for b in self.bullets:
            b.x += b.vx * dt
            b.y += b.vy * dt
            if b.x + b.w < 0 or b.x > WIDTH or b.y + b.h < PLAY_TOP or b.y > HEIGHT:
                b.alive = False
        for pu in self.powerups:
            pu.vx = -POWERUP_DRIFT_SPEED
            pu.x += pu.vx * dt
            pu.y += pu.vy * dt
            pu.age += dt
            if pu.age >= pu.lifetime or pu.x + pu.w < 0:
                pu.alive = False
        for e in self.enemies:
            if e.x + e.w < -20:
                e.alive = False

    # 8
    def _collisions(self) -> None:
        # player bullets vs enemies
        for b in self.bullets:
            if not b.alive or b.owner < 0:
                continue
            for e in self.enemies:
                if not e.alive or not aabb(b, e):
                    continue
                b.alive = False
                if damage_enemy(e, b.damage):
                    self._kill_enemy(e, b.owner, award=True)
                else:
                    e.hit_flash = HIT_FLASH_TIME
                    self._emit("enemy_hit", b.x + b.w / 2, b.y + b.h / 2, kind=e.kind)
                break

        # enemy bullets vs players
        for b in self.bullets:
            if not b.alive or b.owner >= 0:
                continue
            for p in self.players:
                if not p.alive or not aabb(b, p):
                    continue
                res = apply_damage(p, b.damage, COOP_HIT_INVULN)
                if res == "ignored":
                    continue
                b.alive = False
                self._after_player_hit(p, res)
                break

        # enemy contact vs players
        for e in self.enemies:
            if not e.alive:
                continue
            for p in self.players:
                if not p.alive or not aabb(e, p):
                    continue
                res = apply_damage(p, e.contact_damage, COOP_HIT_INVULN)
                if res == "ignored":
                    continue
                self._after_player_hit(p, res)
                if not e.is_boss:
                    e.alive = False
                    cx, cy = e.center
                    self._emit("enemy_killed", cx, cy, -1, kind=e.kind, points=e.points, boss=False)
                    break

        # power-ups
        for pu in self.powerups:
            if not pu.alive:
                continue
            for p in self.players:
                if p.alive and aabb(pu, p):
                    apply_powerup(p, pu.kind)
                    pu.alive = False
                    self._emit("powerup_pickup", pu.x + pu.w / 2, pu.y + pu.h / 2, p.index, kind=pu.kind)
                    break

    def _kill_enemy(self, e: Enemy, killer: int, award: bool) -> None:
        cx, cy = e.center
        if award:
            self.score.add_kill(e.points, killer)
        self._emit("enemy_killed", cx, cy, killer, kind=e.kind, points=e.points, boss=e.is_boss)
        if e.is_boss:
            for i in range(2):
                self._drop_powerup(cx, cy + (i - 0.5) * 40)
        elif self.rng.random() < COOP_DROP_CHANCE:
            self._drop_powerup(cx, cy)

    def _drop_powerup(self, cx: float, cy: float) -> None:
        kind = self.rng.choice(POWERUP_KINDS)
        y = min(max(cy - POWERUP_SIZE / 2, PLAY_TOP), HEIGHT - POWERUP_SIZE)
        pu = PowerUp(kind=kind, x=cx - POWERUP_SIZE / 2, y=y, vx=-POWERUP_DRIFT_SPEED)
        self.powerups.append(pu)
        self._emit("powerup_spawn", cx, y + POWERUP_SIZE / 2, kind=kind)

    def _after_player_hit(self, p: Player, res: str) -> None:
        cx, cy = p.center
        if res == "shielded":
            self._emit("player_hit", cx, cy, p.index, shielded=True)
            return
        self.score.break_combo()
        self._emit("player_hit", cx, cy, p.index, shielded=False)
        if res == "killed":
            p.state = "downed"
            p.down_timer = BLEED_OUT_TIME
            p.revive_progress = 0.0
            p.dash_time = 0.0
            self._emit("player_down", cx, cy, p.index)

    # 10
    def _check_all_down(self) -> None:
        if any(p.alive for p in self.players):
            return
        if self.lives > 0:
            self.lives -= 1
            for p in self.players:
                if not p.alive:
                    reset_for_respawn(p)
                    cx, cy = p.center
                    self._emit("player_respawn", cx, cy, p.index)
        else:
            self.state = "game_over"
            self._emit("game_over")

    # 11
    def _check_wave_clear(self) -> None:
        if self.state == "wave" and not self.plan and not self.enemies:
            bonus = WAVE_CLEAR_BONUS * self.wave
            self.score.add_bonus(bonus)
            self._emit("wave_clear", wave=self.wave, bonus=bonus)
            self.state = "intermission"
            self.state_timer = INTERMISSION_TIME
