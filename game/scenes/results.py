"""End-of-match results screen."""
from __future__ import annotations

import math
from typing import Dict

import pygame

from game import input as inp
from game import settings as S
from game.fx import Starfield
from game.scenes.base import Scene


class ResultsScene(Scene):
    def __init__(self, app, mode: str, results: Dict, best: int = 0, is_new: bool = False) -> None:
        super().__init__(app)
        self.mode = mode
        self.results = results
        self.best = best
        self.is_new = is_new
        self.stars = Starfield(0.6)
        self.t = 0.0

    def handle_event(self, event) -> None:
        if inp.is_confirm(event):
            from game.scenes.play import PlayScene
            self.app.change_scene(PlayScene(self.app, self.mode))
        elif inp.is_back(event):
            from game.scenes.menu import MenuScene
            self.app.change_scene(MenuScene(self.app))

    def update(self, dt: float) -> None:
        self.t += dt
        self.stars.update(dt)

    def _center(self, surf, font, text, color, y) -> None:
        img = font.render(text, True, color)
        surf.blit(img, img.get_rect(center=(S.WIDTH // 2, y)))

    def draw(self, surf) -> None:
        a = self.app.assets
        r = self.results
        self.stars.draw(surf, a)
        veil = pygame.Surface((S.WIDTH, S.HEIGHT), pygame.SRCALPHA)
        veil.fill((0, 0, 10, 150))
        surf.blit(veil, (0, 0))
        if r.get("mode") == "coop":
            self._center(surf, a.font_title, "MISSION OVER", (255, 110, 110), 100)
            self._center(surf, a.font_big, "Wave reached: %d" % r["wave"], S.WHITE, 190)
            self._center(surf, a.font_big, "Score: %d" % r["score"], S.ACCENT, 240)
            self._center(surf, a.font_hud, "High score: %d" % self.best, S.TEXT_DIM, 285)
            if self.is_new:
                pulse = 200 + int(55 * abs(math.sin(self.t * 4)))
                self._center(surf, a.font_big, "NEW RECORD!", (pulse, pulse, 80), 325)
            y = 375
            for i, k in enumerate(r["kills"]):
                col = S.P1_COLOR if i == 0 else S.P2_COLOR
                self._center(surf, a.font_hud, "Pilot %d  -  %d kills" % (i + 1, k), col, y)
                y += 28
        else:
            win = r["winner"]
            if r.get("vs_cpu"):
                text = "YOU WIN" if win == 0 else "CPU WINS"
            else:
                text = "PLAYER %d WINS" % (win + 1)
            col = S.P1_COLOR if win == 0 else S.P2_COLOR
            self._center(surf, a.font_title, text, col, 140)
            rw = r["round_wins"]
            self._center(surf, a.font_big, "Rounds  %d - %d" % (rw[0], rw[1]), S.WHITE, 250)
            self._center(surf, a.font_hud, "Rounds played: %d" % r["rounds_played"], S.TEXT_DIM, 300)
        self._center(surf, a.font_small, "Enter: play again     Esc: main menu", S.TEXT_DIM, S.HEIGHT - 40)
