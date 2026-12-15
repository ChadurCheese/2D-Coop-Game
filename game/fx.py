"""Visual effects: particles, screen shake, parallax starfield, banners."""
from __future__ import annotations

import math
import random
from typing import List, Optional, Tuple

import pygame

from game import settings as S

MAX_PARTICLES = 600


class ParticleSystem:
    def __init__(self, seed: int = 7) -> None:
        self.rng = random.Random(seed)
        # [x, y, vx, vy, life, max_life, color, size]
        self.items: List[list] = []

    def burst(self, x: float, y: float, color, count: int = 12, speed: float = 160.0, life: float = 0.5) -> None:
        for _ in range(count):
            if len(self.items) >= MAX_PARTICLES:
                break
            ang = self.rng.uniform(0, math.tau)
            sp = self.rng.uniform(0.25, 1.0) * speed
            lf = life * self.rng.uniform(0.6, 1.2)
            self.items.append([x, y, math.cos(ang) * sp, math.sin(ang) * sp, lf, lf, color,
                               self.rng.uniform(1.5, 3.5)])

    def update(self, dt: float) -> None:
        drag = max(0.0, 1.0 - 3.0 * dt)
        alive = []
        for p in self.items:
            p[4] -= dt
            if p[4] <= 0:
                continue
            p[0] += p[2] * dt
            p[1] += p[3] * dt
            p[2] *= drag
            p[3] *= drag
            alive.append(p)
        self.items = alive

    def draw(self, surf: pygame.Surface, offset: Tuple[int, int] = (0, 0)) -> None:
        for x, y, _vx, _vy, life, max_life, color, size in self.items:
            f = max(0.0, life / max_life)
            r = max(1, int(size * (0.4 + 0.6 * f)))
            d = r * 2 + 2
            s = pygame.Surface((d, d), pygame.SRCALPHA)
            pygame.draw.circle(s, (color[0], color[1], color[2], int(255 * f)), (d // 2, d // 2), r)
            surf.blit(s, (int(x + offset[0]) - d // 2, int(y + offset[1]) - d // 2))


class ScreenShake:
    def __init__(self, seed: int = 11) -> None:
        self.intensity = 0.0
        self.rng = random.Random(seed)

    def add(self, intensity: float) -> None:
        self.intensity = min(20.0, max(self.intensity, intensity))

    def update(self, dt: float) -> None:
        self.intensity = max(0.0, self.intensity - 30.0 * dt)

    def offset(self) -> Tuple[int, int]:
        if self.intensity <= 0.2:
            return (0, 0)
        i = self.intensity
        return (int(self.rng.uniform(-i, i)), int(self.rng.uniform(-i, i)))


class Starfield:
    LAYERS = ((40, 20.0, 1, 110), (60, 45.0, 1, 170), (90, 90.0, 2, 255))

    def __init__(self, speed_scale: float = 1.0, seed: int = 3) -> None:
        self.speed_scale = speed_scale
        self.rng = random.Random(seed)
        self.bg_x = 0.0
        self.layers = []
        for count, speed, size, bright in self.LAYERS:
            stars = [[self.rng.uniform(0, S.WIDTH), self.rng.uniform(S.PLAY_TOP, S.HEIGHT)]
                     for _ in range(count)]
            self.layers.append((stars, speed, size, bright))

    def update(self, dt: float) -> None:
        k = self.speed_scale
        self.bg_x = (self.bg_x + 10.0 * k * dt) % (S.WIDTH * 2)
        for stars, speed, _size, _b in self.layers:
            for st in stars:
                st[0] -= speed * k * dt
                if st[0] < 0:
                    st[0] += S.WIDTH
                    st[1] = self.rng.uniform(S.PLAY_TOP, S.HEIGHT)

    def draw(self, surf: pygame.Surface, assets) -> None:
        x = -int(self.bg_x)
        imgs = (assets.space, assets.space_flipped)
        i = 0
        while x < S.WIDTH:
            if x + S.WIDTH > 0:
                surf.blit(imgs[i % 2], (x, 0))
            x += S.WIDTH
            i += 1
        for stars, _speed, size, bright in self.layers:
            col = (bright, bright, bright)
            for sx, sy in stars:
                if size == 1:
                    surf.set_at((int(sx) % S.WIDTH, int(sy)), col)
                else:
                    pygame.draw.rect(surf, col, (int(sx), int(sy), size, size))


class Banner:
    def __init__(self, text: str, color=S.WHITE, duration: float = 2.0, flash: bool = False,
                 y: Optional[int] = None) -> None:
        self.text = text
        self.color = color
        self.duration = duration
        self.age = 0.0
        self.flash = flash
        self.y = y if y is not None else S.HEIGHT // 3

    @property
    def done(self) -> bool:
        return self.age >= self.duration

    def update(self, dt: float) -> None:
        self.age += dt

    def alpha(self) -> float:
        fade = min(0.3, self.duration / 3.0)
        a = min(1.0, self.age / fade, (self.duration - self.age) / fade)
        return max(0.0, a)

    def draw(self, surf: pygame.Surface, font: pygame.font.Font) -> None:
        if self.done:
            return
        if self.flash and int(self.age * 6) % 2 == 1:
            col = (255, 255, 255)
        else:
            col = self.color
        img = font.render(self.text, True, col)
        if img.get_width() > S.WIDTH - 20:
            sc = (S.WIDTH - 20) / img.get_width()
            img = pygame.transform.smoothscale(img, (int(img.get_width() * sc), int(img.get_height() * sc)))
        img.set_alpha(int(255 * self.alpha()))
        surf.blit(img, img.get_rect(center=(S.WIDTH // 2, self.y)))


class PopupText:
    """Small rising text label."""

    def __init__(self, text: str, x: float, y: float, color) -> None:
        self.text, self.x, self.y, self.color = text, x, y, color
        self.age = 0.0
        self.duration = 0.9

    @property
    def done(self) -> bool:
        return self.age >= self.duration

    def update(self, dt: float) -> None:
        self.age += dt
        self.y -= 30.0 * dt

    def draw(self, surf: pygame.Surface, font: pygame.font.Font) -> None:
        img = font.render(self.text, True, self.color)
        img.set_alpha(int(255 * max(0.0, 1.0 - self.age / self.duration)))
        surf.blit(img, img.get_rect(center=(int(self.x), int(self.y))))
