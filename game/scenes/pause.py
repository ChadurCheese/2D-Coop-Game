"""Pause overlay."""
from __future__ import annotations

import pygame

from game import input as inp
from game import settings as S
from game.scenes.base import Scene

ITEMS = ["Resume", "Restart", "Main Menu"]


class PauseScene(Scene):
    def __init__(self, app, play_scene) -> None:
        super().__init__(app)
        self.play = play_scene
        self.index = 0

    def _activate(self) -> None:
        if self.index == 0:
            self.app.change_scene(self.play)
        elif self.index == 1:
            from game.scenes.play import PlayScene
            self.app.change_scene(PlayScene(self.app, self.play.mode))
        else:
            from game.scenes.menu import MenuScene
            self.app.change_scene(MenuScene(self.app))

    def handle_event(self, event) -> None:
        if inp.is_back(event) or (event.type == pygame.KEYDOWN and event.key == pygame.K_p):
            self.app.change_scene(self.play)
        elif inp.is_up(event):
            self.index = (self.index - 1) % len(ITEMS)
        elif inp.is_down(event):
            self.index = (self.index + 1) % len(ITEMS)
        elif inp.is_confirm(event):
            self._activate()

    def draw(self, surf) -> None:
        self.play.draw(surf)
        dim = pygame.Surface((S.WIDTH, S.HEIGHT), pygame.SRCALPHA)
        dim.fill((0, 0, 12, 170))
        surf.blit(dim, (0, 0))
        a = self.app.assets
        t = a.font_title.render("Paused", True, S.WHITE)
        surf.blit(t, t.get_rect(center=(S.WIDTH // 2, 150)))
        y = 240
        for i, label in enumerate(ITEMS):
            col = S.ACCENT if i == self.index else (200, 205, 225)
            img = a.font_big.render(label, True, col)
            surf.blit(img, img.get_rect(center=(S.WIDTH // 2, y)))
            y += 52
