"""Gameplay scene for co-op and versus modes."""
from __future__ import annotations

from typing import Dict, List, Optional

import pygame

from game import highscore
from game import input as inp
from game import settings as S
from game.draw import (draw_bullet, draw_enemy, draw_player, draw_powerup, draw_wall)
from game.fx import Banner, ParticleSystem, PopupText, ScreenShake, Starfield
from game.hud import draw_hud
from game.logic.coop import CoopWorld
from game.logic.entities import GameEvent, InputState
from game.logic.versus import VersusWorld
from game.scenes.base import Scene

MODES = ("coop2", "coop1", "versus", "versus_cpu")
POWER_NAMES = {"shield": "SHIELD", "triple": "TRIPLE SHOT", "rapid": "RAPID FIRE", "heal": "REPAIR"}
OVER_DELAY = 2.0


class PlayScene(Scene):
    def __init__(self, app, mode: str) -> None:
        super().__init__(app)
        if mode not in MODES:
            raise ValueError("unknown mode: %r" % (mode,))
        self.mode = mode
        seed = app.seed
        self.is_coop = mode.startswith("coop")
        if mode == "coop2":
            self.world = CoopWorld(2, seed)
        elif mode == "coop1":
            self.world = CoopWorld(1, seed)
        else:
            self.world = VersusWorld(vs_cpu=(mode == "versus_cpu"), seed=seed)
        self.random_input = inp.RandomInput(seed) if seed is not None else None
        self.stars = Starfield(1.0 if self.is_coop else 0.4)
        self.particles = ParticleSystem()
        self.shake = ScreenShake()
        self.banners: List[Banner] = []
        self.popups: List[PopupText] = []
        self.t = 0.0
        self.over_timer = 0.0
        self.last_enemy_shot_sound = -1.0
        self.trails: List[List] = [[] for _ in range(len(self.world.players))]
        self.trail_clock = 0.0
        self.high = highscore.get_high_score(self.world.mode_key) if self.is_coop else 0
        self.canvas = pygame.Surface((S.WIDTH, S.HEIGHT))
        self._process_events()

    # ---- input -------------------------------------------------------
    def handle_event(self, event) -> None:
        if event.type == pygame.KEYDOWN and event.key in (pygame.K_ESCAPE, pygame.K_p):
            from game.scenes.pause import PauseScene
            self.app.change_scene(PauseScene(self.app, self))

    def _inputs(self, dt: float) -> List[InputState]:
        n = len(self.world.players)
        if self.random_input is not None:
            return [self.random_input.read(i, dt) for i in range(n)]
        keys = pygame.key.get_pressed()
        return [inp.read_player(keys, i) for i in range(n)]

    # ---- update ------------------------------------------------------
    def update(self, dt: float) -> None:
        self.t += dt
        self.stars.update(dt)
        self.particles.update(dt)
        self.shake.update(dt)
        for b in self.banners:
            b.update(dt)
        for p in self.popups:
            p.update(dt)
        self.banners = [b for b in self.banners if not b.done]
        self.popups = [p for p in self.popups if not p.done]

        if not self.world.is_over:
            self.world.update(dt, self._inputs(dt))
        self._process_events()
        self._update_trails(dt)

        if self.world.is_over:
            self.over_timer += dt
            if self.over_timer >= OVER_DELAY:
                self._finish()

    def _update_trails(self, dt: float) -> None:
        self.trail_clock += dt
        if self.trail_clock < 0.03:
            return
        self.trail_clock = 0.0
        for p, tr in zip(self.world.players, self.trails):
            if p.is_dashing:
                tr.append((p.x, p.y))
                del tr[:-3]
            elif tr:
                tr.pop(0)

    def _finish(self) -> None:
        from game.scenes.results import ResultsScene
        results = self.world.results()
        best, is_new = 0, False
        if self.is_coop:
            if self.random_input is None:
                best, is_new = highscore.submit_score(self.world.mode_key, self.world.score.score)
            else:  # automated runs must not touch the real high-score file
                best = highscore.get_high_score(self.world.mode_key)
        self.app.change_scene(ResultsScene(self.app, self.mode, results, best, is_new))

    # ---- events -> effects ------------------------------------------
    def _process_events(self) -> None:
        a = self.app.assets
        for ev in self.world.drain_events():
            k = ev.kind
            if k == "shot":
                if ev.player == 0:
                    a.play("tiefire")
                elif ev.player == 1:
                    a.play("xwingfire")
                elif self.t - self.last_enemy_shot_sound >= 0.12:
                    self.last_enemy_shot_sound = self.t
                    a.play("tiefire", 0.25)
            elif k == "player_hit":
                a.play("tiehit" if ev.player == 0 else "xwinghit")
                self.shake.add(5)
                col = (140, 240, 255) if ev.data.get("shielded") else (255, 120, 80)
                self.particles.burst(ev.x, ev.y, col, 8, 150, 0.4)
            elif k == "enemy_hit":
                self.particles.burst(ev.x, ev.y, (255, 240, 200), 4, 120, 0.25)
            elif k == "enemy_killed":
                col = S.ENEMY_COLORS.get(str(ev.data.get("kind")), S.WHITE)
                if ev.data.get("boss"):
                    for dx, dy in ((0, 0), (-40, 30), (30, -35)):
                        self.particles.burst(ev.x + dx, ev.y + dy, col, 45, 320, 0.9)
                    self.shake.add(14)
                else:
                    self.particles.burst(ev.x, ev.y, col, 18, 200, 0.55)
                    self.shake.add(3)
                a.play("xwinghit", 0.5)
            elif k == "player_down":
                col = S.P1_COLOR if ev.player == 0 else S.P2_COLOR
                self.particles.burst(ev.x, ev.y, col, 40, 260, 0.8)
                self.shake.add(8)
                self.popups.append(PopupText("DOWN!", ev.x, ev.y - 30, (255, 120, 120)))
            elif k == "powerup_pickup":
                kind = str(ev.data.get("kind"))
                col = S.POWERUP_COLORS.get(kind, S.WHITE)
                self.particles.burst(ev.x, ev.y, col, 14, 160, 0.5)
                self.popups.append(PopupText(POWER_NAMES.get(kind, kind.upper()), ev.x, ev.y - 20, col))
            elif k == "player_revived":
                self.popups.append(PopupText("REVIVED!", ev.x, ev.y - 30, S.P1_COLOR))
                self.banners.append(Banner("REVIVED!", S.P1_COLOR, 1.0, y=S.HEIGHT // 2))
            elif k == "wave_start":
                if ev.data.get("boss"):
                    self.banners.append(Banner("WARNING - NULLWARDEN APPROACHES", (255, 70, 70), 3.0, flash=True))
                else:
                    self.banners.append(Banner("WAVE %d" % ev.data.get("wave", 0), S.ACCENT, 1.8))
            elif k == "wave_clear":
                self.banners.append(Banner("WAVE CLEAR +%d" % ev.data.get("bonus", 0), (120, 240, 160), 2.0))
            elif k == "round_over":
                if ev.player < 0:
                    text, col = "DRAW", S.WHITE
                else:
                    text = "PLAYER %d TAKES THE ROUND" % (ev.player + 1)
                    col = S.P1_COLOR if ev.player == 0 else S.P2_COLOR
                self.banners.append(Banner(text, col, 2.2))
            elif k == "player_respawn":
                self.particles.burst(ev.x, ev.y, S.WHITE, 16, 180, 0.5)
            elif k == "game_over":
                self.banners.append(Banner("ALL PILOTS DOWN", (255, 90, 90), 2.0))
            elif k == "match_over":
                self.banners.append(Banner("MATCH OVER", S.ACCENT, 2.0))

    # ---- drawing -----------------------------------------------------
    def draw(self, surf: pygame.Surface) -> None:
        a = self.app.assets
        c = self.canvas
        w = self.world
        self.stars.draw(c, a)
        if not self.is_coop:
            draw_wall(c, w.wall, self.t)
        for pu in w.powerups:
            draw_powerup(c, pu, self.t)
        if self.is_coop:
            for e in w.enemies:
                draw_enemy(c, e, self.t)
        for b in w.bullets:
            draw_bullet(c, b)
        for p, tr in zip(w.players, self.trails):
            draw_player(c, a, p, self.t, tr)
        self.particles.draw(c)
        for pop in self.popups:
            pop.draw(c, a.font_hud)
        surf.fill((0, 0, 0))
        surf.blit(c, self.shake.offset())
        for b in self.banners:
            b.draw(surf, a.font_big)
        if not self.is_coop:
            self._draw_countdown(surf)
        draw_hud(surf, a, w, self.mode, self.high)

    def _draw_countdown(self, surf: pygame.Surface) -> None:
        w = self.world
        if w.state != "countdown":
            return
        a = self.app.assets
        if w.state_timer <= 0.5:
            text, col = "FIGHT!", (255, 90, 90)
        else:
            text, col = "ROUND %d" % w.round_number, S.WHITE
        img = a.font_title.render(text, True, col)
        surf.blit(img, img.get_rect(center=(S.WIDTH // 2, S.HEIGHT // 2)))
