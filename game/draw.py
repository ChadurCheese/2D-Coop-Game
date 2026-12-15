"""Procedural drawing helpers for ships, enemies, bullets, power-ups, walls."""
from __future__ import annotations

import math
from typing import List, Optional, Tuple

import pygame

from game import settings as S

_LETTERS = {"shield": "S", "triple": "T", "rapid": "R", "heal": "+"}
_font_cache = {}


def reset_caches() -> None:
    """Drop cached Font objects; they become invalid after pygame.quit()."""
    _font_cache.clear()


def _font(size: int) -> pygame.font.Font:
    f = _font_cache.get(size)
    if f is None:
        f = pygame.font.Font(None, size)
        _font_cache[size] = f
    return f


def _tint(img: pygame.Surface, amount: int) -> pygame.Surface:
    out = img.copy()
    out.fill((amount, amount, amount, 255), special_flags=pygame.BLEND_RGBA_MULT)
    return out


def draw_player(surf: pygame.Surface, assets, p, t: float,
                trail: Optional[List[Tuple[float, float]]] = None) -> None:
    if p.state == "dead":
        return
    facing = 1 if p.facing >= 0 else -1
    img = assets.ship_images[p.index][facing]
    x, y = int(p.x), int(p.y)
    if p.state == "downed":
        surf.blit(_tint(img, 80), (x, y))
        cx, cy = int(p.x + p.w / 2), int(p.y + p.h / 2)
        r = int(max(p.w, p.h) * 0.65)
        pygame.draw.circle(surf, (90, 90, 110), (cx, cy), r, 1)
        if p.revive_progress > 0:
            frac = min(1.0, p.revive_progress / S.REVIVE_TIME)
            rect = pygame.Rect(cx - r, cy - r, r * 2, r * 2)
            pygame.draw.arc(surf, S.P1_COLOR if p.index == 0 else S.P2_COLOR, rect,
                            math.pi / 2, math.pi / 2 + math.tau * frac, 4)
        txt = _font(24).render("%d" % max(0, math.ceil(p.down_timer)), True, S.WHITE)
        surf.blit(txt, txt.get_rect(center=(cx, y - 10)))
        return
    if trail and p.is_dashing:
        for i, (tx, ty) in enumerate(trail):
            ghost = img.copy()
            ghost.set_alpha(50 + 40 * i)
            surf.blit(ghost, (int(tx), int(ty)))
    blink_hidden = p.invuln > 0 and not p.is_dashing and int(t / 0.1) % 2 == 1
    if not blink_hidden:
        if p.hit_flash > 0:
            surf.blit(assets.ship_flash[p.index][facing], (x, y))
        else:
            surf.blit(img, (x, y))
    if p.shield > 0:
        cx, cy = int(p.x + p.w / 2), int(p.y + p.h / 2)
        r = int(max(p.w, p.h) * 0.62)
        s = pygame.Surface((r * 2 + 4, r * 2 + 4), pygame.SRCALPHA)
        pulse = 0.7 + 0.3 * math.sin(t * 8)
        if p.shield < 1.5 and int(t * 8) % 2 == 0:
            pulse *= 0.4
        pygame.draw.circle(s, (80, 220, 255, int(60 * pulse)), (r + 2, r + 2), r)
        pygame.draw.circle(s, (140, 240, 255, int(200 * pulse)), (r + 2, r + 2), r, 2)
        surf.blit(s, (cx - r - 2, cy - r - 2))


def _overlay_flash(surf: pygame.Surface, rect: pygame.Rect, shape_fn) -> None:
    s = pygame.Surface(rect.size, pygame.SRCALPHA)
    shape_fn(s, (255, 255, 255, 170), (-rect.x, -rect.y))
    surf.blit(s, rect.topleft)


def draw_enemy(surf: pygame.Surface, e, t: float) -> None:
    color = S.ENEMY_COLORS[e.kind]
    x, y, w, h = int(e.x), int(e.y), int(e.w), int(e.h)
    cx, cy = x + w // 2, y + h // 2
    flash = e.hit_flash > 0

    def shapes(target, col_override=None, off=(0, 0)):
        ox, oy = off
        c = col_override or color
        dark = tuple(max(0, v // 2) for v in c[:3]) + ((c[3],) if len(c) > 3 else ())
        X, Y = x + ox, y + oy
        CX, CY = cx + ox, cy + oy
        if e.kind == "skitter":
            pts = [(CX, Y), (X + w, CY), (CX, Y + h), (X, CY)]
            pygame.draw.polygon(target, c, pts)
            pygame.draw.polygon(target, dark, pts, 2)
            if col_override is None:
                pr = 4 + int(2 * (0.5 + 0.5 * math.sin(t * 8 + e.age)))
                pygame.draw.circle(target, (255, 240, 255), (CX, CY), pr)
        elif e.kind == "lancer":
            hull = [(X + 8, Y + h * 0.2), (X + w * 0.45, Y), (X + w, Y + h * 0.25),
                    (X + w, Y + h * 0.75), (X + w * 0.45, Y + h), (X + 8, Y + h * 0.8), (X, CY)]
            fins = [[(X + w * 0.6, Y + 2), (X + w, Y - 6), (X + w * 0.85, Y + 8)],
                    [(X + w * 0.6, Y + h - 2), (X + w, Y + h + 6), (X + w * 0.85, Y + h - 8)]]
            for f in fins:
                pygame.draw.polygon(target, dark, f)
            pygame.draw.polygon(target, c, hull)
            pygame.draw.polygon(target, dark, hull, 2)
            pygame.draw.rect(target, dark, (X - 10, CY - 3, 20, 6))
            if col_override is None:
                pygame.draw.circle(target, (255, 230, 180), (CX + 4, CY), 5)
        elif e.kind == "rammer":
            pts = [(X, CY), (X + w, Y), (X + w * 0.7, CY), (X + w, Y + h)]
            if col_override is None:
                windup = e.age < S.RAMMER_WINDUP
                flick = 6 + int(5 * abs(math.sin(t * 30)))
                if not (windup and int(t * 14) % 2 == 0):
                    flame = [(X + w * 0.7, CY - 5), (X + w * 0.7 + flick + 6, CY), (X + w * 0.7, CY + 5)]
                    pygame.draw.polygon(target, (255, 200, 80), flame)
                if windup and int(t * 14) % 2 == 0:
                    c = (255, 255, 255)
            pygame.draw.polygon(target, c, pts)
            pygame.draw.polygon(target, dark, pts, 2)
        else:  # warden
            r = min(w, h) // 2
            outer = r + 14
            pygame.draw.circle(target, dark, (CX, CY), r + 6)
            pygame.draw.circle(target, c, (CX, CY), r)
            pygame.draw.circle(target, dark, (CX, CY), r, 4)
            for i in range(6):
                a0 = t * 0.9 + i * math.tau / 6
                rect = pygame.Rect(CX - outer, CY - outer, outer * 2, outer * 2)
                pygame.draw.arc(target, c if col_override else (140, 240, 230), rect, a0, a0 + 0.55, 4)
            if col_override is None:
                eye = (255, 60, 60) if e.phase >= 2 else (230, 255, 255)
                er = 14 + int(3 * math.sin(t * 6))
                pygame.draw.circle(target, (20, 30, 40), (CX - 6, CY), er + 5)
                pygame.draw.circle(target, eye, (CX - 6, CY), er)
                pygame.draw.circle(target, (20, 20, 30), (CX - 10, CY), er // 3)

    shapes(surf)
    if flash:
        pad = 24
        rect = pygame.Rect(x - pad - (30 if e.is_boss else 0), y - pad - (30 if e.is_boss else 0),
                           w + 2 * pad + (60 if e.is_boss else 0), h + 2 * pad + (60 if e.is_boss else 0))
        s = pygame.Surface(rect.size, pygame.SRCALPHA)
        shapes(s, (255, 255, 255, 170), (-rect.x, -rect.y))
        surf.blit(s, rect.topleft)
    if not e.is_boss and e.hp < e.max_hp:
        bw = max(20, w)
        bx, by = x + (w - bw) // 2, y - 8
        pygame.draw.rect(surf, (40, 40, 50), (bx, by, bw, 4))
        pygame.draw.rect(surf, (90, 230, 120), (bx, by, int(bw * max(0, e.hp) / e.max_hp), 4))


def draw_bullet(surf: pygame.Surface, b) -> None:
    x, y, w, h = int(b.x), int(b.y), int(b.w), int(b.h)
    if b.owner >= 0:
        col = S.P1_COLOR if b.owner == 0 else S.P2_COLOR
        sign = 1 if b.vx >= 0 else -1
        tail = (x if sign > 0 else x + w, y + h // 2)
        pygame.draw.line(surf, tuple(v // 2 for v in col), tail, (tail[0] - sign * 14, tail[1] - int(b.vy * 0.02)), 2)
        pygame.draw.rect(surf, col, (x, y, w, h), border_radius=2)
        pygame.draw.rect(surf, (255, 255, 255), (x + 2, y + 1, max(1, w - 4), max(1, h - 2)), border_radius=1)
    else:
        c = (int(b.x + b.w / 2), int(b.y + b.h / 2))
        r = int(b.w // 2)
        pygame.draw.circle(surf, (120, 60, 20), c, r + 2)
        pygame.draw.circle(surf, S.ENEMY_BULLET_COLOR, c, r)
        pygame.draw.circle(surf, (255, 240, 200), c, max(1, r // 2))


def draw_powerup(surf: pygame.Surface, pu, t: float) -> None:
    if pu.blinking and int(pu.age / 0.15) % 2 == 1:
        return
    bob = int(3 * math.sin(t * 4 + pu.x * 0.05))
    cx, cy = int(pu.x + pu.w / 2), int(pu.y + pu.h / 2) + bob
    col = S.POWERUP_COLORS[pu.kind]
    r = int(pu.w // 2)
    glow = pygame.Surface((r * 4, r * 4), pygame.SRCALPHA)
    pygame.draw.circle(glow, col + (60,), (r * 2, r * 2), r + 5)
    surf.blit(glow, (cx - r * 2, cy - r * 2))
    pygame.draw.circle(surf, tuple(v // 3 for v in col), (cx, cy), r)
    pygame.draw.circle(surf, col, (cx, cy), r, 3)
    txt = _font(24).render(_LETTERS.get(pu.kind, "?"), True, S.WHITE)
    surf.blit(txt, txt.get_rect(center=(cx, cy)))


def draw_wall(surf: pygame.Surface, wall, t: float) -> None:
    x, y, w, h = [int(v) for v in wall]
    pygame.draw.rect(surf, (14, 16, 30), (x, y, w, h))
    pygame.draw.rect(surf, (50, 60, 110), (x, y, w, h), 1)
    cx = x + w // 2
    for i in range(0, h, 12):
        yy = y + (i + int(t * 60)) % h
        a = 0.5 + 0.5 * math.sin(t * 5 + i * 0.2)
        col = (int(60 + 100 * a), int(120 + 100 * a), 255)
        pygame.draw.line(surf, col, (cx, yy), (cx, min(y + h, yy + 6)), 2)
