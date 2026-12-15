"""Heads-up display: top band with health, power-ups, score and status."""
from __future__ import annotations

import math
from typing import Optional

import pygame

from game import settings as S

_PIP_KINDS = ("shield", "triple", "rapid")


def _player_color(i: int):
    return S.P1_COLOR if i == 0 else S.P2_COLOR


def _draw_player_block(surf, assets, p, x: int, align_right: bool) -> None:
    """x is the left edge of the label (P1) or the right edge of the bar (P2)."""
    col = _player_color(p.index)
    label = assets.font_hud.render("P%d" % (p.index + 1), True, col)
    seg_w, seg_h, gap = 11, 12, 2
    bar_w = p.max_hp * (seg_w + gap) - gap
    if align_right:
        bx = x - bar_w - 30
        surf.blit(label, (x - 24, 8))
    else:
        bx = x + 28
        surf.blit(label, (x, 8))
    for i in range(p.max_hp):
        r = pygame.Rect(bx + i * (seg_w + gap), 8, seg_w, seg_h)
        if i < p.hp:
            pygame.draw.rect(surf, col if p.state == "alive" else (110, 110, 120), r)
        else:
            pygame.draw.rect(surf, (50, 54, 72), r)
            pygame.draw.rect(surf, (80, 86, 110), r, 1)
    # Power-up pips and dash dot on the second row.
    py = 29
    px = bx
    for kind in _PIP_KINDS:
        remaining = getattr(p, kind)
        if remaining > 0:
            frac = min(1.0, remaining / S.POWERUP_DURATION[kind])
            c = S.POWERUP_COLORS[kind]
            pygame.draw.circle(surf, tuple(v // 3 for v in c), (px + 5, py), 6)
            pygame.draw.arc(surf, c, pygame.Rect(px - 1, py - 6, 12, 12),
                            math.pi / 2, math.pi / 2 + math.tau * frac, 3)
            px += 16
    ready = p.dash_cooldown <= 0
    dc = (120, 220, 255) if ready else (60, 70, 90)
    pygame.draw.circle(surf, dc, (bx + bar_w - 5, py), 5, 0 if ready else 1)
    if p.state == "downed":
        t = assets.font_small.render("DOWN", True, (255, 120, 120))
        surf.blit(t, (bx, py - 6))
    elif p.state == "dead":
        t = assets.font_small.render("OUT", True, (255, 120, 120))
        surf.blit(t, (bx, py - 6))


def _draw_ship_icon(surf, assets, x: int, y: int) -> None:
    pts = [(x, y + 5), (x + 14, y), (x + 14, y + 10)]
    pygame.draw.polygon(surf, S.ACCENT, pts)


def draw_hud(surf: pygame.Surface, assets, world, mode: str, high_score: int = 0) -> None:
    pygame.draw.rect(surf, S.HUD_BG, (0, 0, S.WIDTH, S.HUD_HEIGHT))
    pygame.draw.line(surf, (50, 56, 90), (0, S.HUD_HEIGHT - 1), (S.WIDTH, S.HUD_HEIGHT - 1))
    players = world.players
    coop = mode.startswith("coop")
    # P1 block at left, P2 block right-aligned to right edge.
    _draw_player_block(surf, assets, players[0], 8, False)
    if len(players) > 1:
        _draw_player_block(surf, assets, players[1], S.WIDTH - 8, True)
    cx = S.WIDTH // 2
    if coop:
        txt = assets.font_hud.render("WAVE %d" % max(1, world.wave), True, S.WHITE)
        surf.blit(txt, txt.get_rect(center=(cx, 13)))
        sc = assets.font_hud.render("%07d" % world.score.score, True, S.ACCENT)
        sc_rect = sc.get_rect(center=(cx, 31))
        surf.blit(sc, sc_rect)
        if world.score.multiplier > 1:
            m = assets.font_hud.render("x%d" % world.score.multiplier, True, (255, 140, 60))
            surf.blit(m, (sc_rect.right + 6, sc_rect.y))
        for i in range(world.lives):
            _draw_ship_icon(surf, assets, cx - 130 + i * 18, 20)
        hi = assets.font_small.render("HI %d" % high_score, True, S.TEXT_DIM)
        surf.blit(hi, (cx + 90, 24))
    else:
        txt = assets.font_hud.render("ROUND %d" % world.round_number, True, S.WHITE)
        surf.blit(txt, txt.get_rect(center=(cx, 13)))
        wins = world.round_wins
        for pi in range(2):
            for k in range(S.VERSUS_ROUNDS_TO_WIN):
                px = cx - 40 + k * 16 if pi == 0 else cx + 40 - k * 16
                filled = k < wins[pi]
                c = _player_color(pi)
                pygame.draw.circle(surf, c if filled else (50, 54, 72), (px, 32), 6)
                pygame.draw.circle(surf, c, (px, 32), 6, 1)
    boss: Optional[object] = getattr(world, "boss", None)
    if coop and boss is not None:
        bw = 400
        bx = cx - bw // 2
        by = S.HUD_HEIGHT + 8
        pygame.draw.rect(surf, (30, 20, 30), (bx, by, bw, 10))
        frac = max(0.0, boss.hp / boss.max_hp)
        pygame.draw.rect(surf, (230, 70, 80) if boss.phase >= 2 else (60, 200, 190), (bx, by, int(bw * frac), 10))
        pygame.draw.rect(surf, (200, 210, 230), (bx, by, bw, 10), 1)
        name = assets.font_small.render(S.ENEMY_DISPLAY_NAMES["warden"].upper(), True, S.WHITE)
        surf.blit(name, name.get_rect(center=(cx, by + 22)))
