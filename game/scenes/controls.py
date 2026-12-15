"""Controls and rules screen."""
from __future__ import annotations

import pygame

from game import input as inp
from game import settings as S
from game.draw import draw_powerup
from game.fx import Starfield
from game.logic.entities import PowerUp
from game.scenes.base import Scene

P1_KEYS = [("Move", "W A S D"), ("Fire", "V or Space"), ("Dash", "B or L-Shift")]
P2_KEYS = [("Move", "Arrow keys"), ("Fire", "Numpad 0 or /"), ("Dash", "Numpad 1 or .")]
GLOBAL = "Esc or P: pause     M: music on/off"
RULES = [
    "Stand near a downed partner to revive them.",
    "Co-op pilots share a pool of team lives.",
    "A Nullwarden boss arrives every 5 waves.",
    "Versus is first to win 2 rounds.",
]
POWERS = [("shield", "Shield"), ("triple", "Triple shot"), ("rapid", "Rapid fire"), ("heal", "Repair")]


class ControlsScene(Scene):
    def __init__(self, app) -> None:
        super().__init__(app)
        self.stars = Starfield(0.5)
        self.t = 0.0

    def handle_event(self, event) -> None:
        if inp.is_back(event) or inp.is_confirm(event):
            from game.scenes.menu import MenuScene
            self.app.change_scene(MenuScene(self.app))

    def update(self, dt: float) -> None:
        self.t += dt
        self.stars.update(dt)

    def _column(self, surf, x, title, color, rows) -> None:
        a = self.app.assets
        surf.blit(a.font_big.render(title, True, color), (x, 70))
        y = 120
        for name, keys in rows:
            surf.blit(a.font_hud.render(name, True, S.TEXT_DIM), (x, y))
            surf.blit(a.font_hud.render(keys, True, S.WHITE), (x + 90, y))
            y += 28

    def draw(self, surf) -> None:
        a = self.app.assets
        self.stars.draw(surf, a)
        veil = pygame.Surface((S.WIDTH, S.HEIGHT), pygame.SRCALPHA)
        veil.fill((0, 0, 10, 140))
        surf.blit(veil, (0, 0))
        t = a.font_big.render("Controls", True, S.ACCENT)
        surf.blit(t, t.get_rect(center=(S.WIDTH // 2, 36)))
        self._column(surf, 120, "Pilot 1", S.P1_COLOR, P1_KEYS)
        self._column(surf, 560, "Pilot 2", S.P2_COLOR, P2_KEYS)
        g = a.font_hud.render(GLOBAL, True, S.WHITE)
        surf.blit(g, g.get_rect(center=(S.WIDTH // 2, 225)))
        y = 260
        for line in RULES:
            r = a.font_hud.render(line, True, (200, 205, 225))
            surf.blit(r, r.get_rect(center=(S.WIDTH // 2, y)))
            y += 24
        px = 120
        for kind, name in POWERS:
            pu = PowerUp(kind, px, 395)
            draw_powerup(surf, pu, self.t)
            surf.blit(a.font_hud.render(name, True, S.WHITE), (px + 30, 399))
            px += 200
        h = a.font_small.render("Esc or Enter: back", True, S.TEXT_DIM)
        surf.blit(h, h.get_rect(center=(S.WIDTH // 2, S.HEIGHT - 30)))
