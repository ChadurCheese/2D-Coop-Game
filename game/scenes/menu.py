"""Main menu."""
from __future__ import annotations

import math

import pygame

from game import highscore
from game import input as inp
from game import settings as S
from game.fx import Starfield
from game.scenes.base import Scene

ITEMS = [
    ("Co-op (2P)", "coop2"),
    ("Solo Survival", "coop1"),
    ("Versus (2P)", "versus"),
    ("Versus CPU", "versus_cpu"),
    ("Controls", "controls"),
    ("Quit", "quit"),
]


class MenuScene(Scene):
    def __init__(self, app) -> None:
        super().__init__(app)
        self.stars = Starfield(1.0)
        self.index = 0
        self.t = 0.0
        self.hi_coop = highscore.get_high_score("coop_2p")
        self.hi_solo = highscore.get_high_score("coop_1p")

    def _activate(self) -> None:
        key = ITEMS[self.index][1]
        if key == "quit":
            self.app.quit()
        elif key == "controls":
            from game.scenes.controls import ControlsScene
            self.app.change_scene(ControlsScene(self.app))
        else:
            from game.scenes.play import PlayScene
            self.app.change_scene(PlayScene(self.app, key))

    def handle_event(self, event) -> None:
        if inp.is_up(event):
            self.index = (self.index - 1) % len(ITEMS)
        elif inp.is_down(event):
            self.index = (self.index + 1) % len(ITEMS)
        elif inp.is_confirm(event):
            self._activate()
        elif inp.is_back(event):
            self.app.quit()

    def update(self, dt: float) -> None:
        self.t += dt
        self.stars.update(dt)

    def draw(self, surf) -> None:
        a = self.app.assets
        self.stars.draw(surf, a)
        veil = pygame.Surface((S.WIDTH, S.HEIGHT), pygame.SRCALPHA)
        veil.fill((0, 0, 10, 90))
        surf.blit(veil, (0, 0))
        title = a.font_title.render("Dual of the Fates", True, S.WHITE)
        bob = int(4 * math.sin(self.t * 2))
        surf.blit(title, title.get_rect(center=(S.WIDTH // 2 - 30, 80 + bob)))
        v2 = a.font_big.render("V2", True, S.ACCENT)
        surf.blit(v2, v2.get_rect(midleft=(S.WIDTH // 2 - 30 + title.get_width() // 2 + 12, 90 + bob)))
        y = 160
        for i, (label, _k) in enumerate(ITEMS):
            sel = i == self.index
            col = S.ACCENT if sel else (200, 205, 225)
            txt = a.font_big.render(label, True, col)
            r = txt.get_rect(center=(S.WIDTH // 2, y))
            if sel:
                pygame.draw.polygon(surf, S.ACCENT, [(r.left - 34, y - 9), (r.left - 14, y), (r.left - 34, y + 9)])
            surf.blit(txt, r)
            y += 46
        hi = a.font_hud.render("HIGH SCORE   Co-op %d    Solo %d" % (self.hi_coop, self.hi_solo), True, S.TEXT_DIM)
        surf.blit(hi, hi.get_rect(center=(S.WIDTH // 2, S.HEIGHT - 50)))
        hint = a.font_small.render("W/S or Up/Down to choose   Enter to select   M toggles music", True, S.TEXT_DIM)
        surf.blit(hint, hint.get_rect(center=(S.WIDTH // 2, S.HEIGHT - 24)))
