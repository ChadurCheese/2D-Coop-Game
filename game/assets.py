"""Asset loading: images, fonts and sounds, with silent fallbacks."""
from __future__ import annotations

from typing import Dict, List

import pygame

from game import settings as S


class _Silent:
    """Stand-in for a sound when audio is unavailable."""

    def play(self, *args, **kwargs):
        return None

    def set_volume(self, *args, **kwargs):
        return None

    def stop(self):
        return None


class _StarFont(pygame.font.Font):
    """The decorative font has broken capital V, Q and U glyphs; use the lowercase forms."""

    _FIX = {ord("V"): "v", ord("Q"): "q", ord("U"): "u"}

    def render(self, text, antialias, color, *args):
        return super().render(str(text).translate(self._FIX), antialias, color, *args)


class Assets:
    def __init__(self) -> None:
        self.audio_ok = False
        try:
            if not pygame.mixer.get_init():
                pygame.mixer.init()
            self.audio_ok = True
        except Exception:
            self.audio_ok = False

        size = (S.SHIP_W, S.SHIP_H)
        tie = pygame.image.load(str(S.ASSET_DIR / "tieFighter.png")).convert_alpha()
        xw = pygame.image.load(str(S.ASSET_DIR / "xwing.png")).convert_alpha()
        tie = pygame.transform.smoothscale(tie, size)
        xw = pygame.transform.smoothscale(xw, size)
        # Both source images face right (the X-wing nose points right).
        self.ship_images: List[Dict[int, pygame.Surface]] = []
        self.ship_flash: List[Dict[int, pygame.Surface]] = []
        for img in (tie, xw):
            flipped = pygame.transform.flip(img, True, False)
            self.ship_images.append({1: img, -1: flipped})
            self.ship_flash.append({1: self._silhouette(img), -1: self._silhouette(flipped)})

        space = pygame.image.load(str(S.ASSET_DIR / "space.jpg")).convert()
        self.space = pygame.transform.smoothscale(space, (S.WIDTH, S.HEIGHT))
        self.space_flipped = pygame.transform.flip(self.space, True, False)

        title_font = str(S.ASSET_DIR / "Starjedi.ttf")
        self.font_title = self._font(title_font, 64)
        self.font_big = self._font(title_font, 36)
        self.font_med = self._font(title_font, 24)
        self.font_hud = pygame.font.Font(None, 26)
        self.font_small = pygame.font.Font(None, 20)

        self.sounds: Dict[str, object] = {}
        for name in ("tiefire", "tiehit", "xwingfire", "xwinghit"):
            self.sounds[name] = self._load_sound(name + ".mp3")

        self.music_on = True
        self._music_started = False
        if self.audio_ok:
            try:
                pygame.mixer.music.load(str(S.SOUND_DIR / "background.mp3"))
                pygame.mixer.music.set_volume(0.35)
                pygame.mixer.music.play(-1)
                self._music_started = True
            except Exception:
                self._music_started = False

        try:
            pygame.display.set_icon(pygame.image.load(str(S.ASSET_DIR / "icon.jpg")))
        except Exception:
            pass

    @staticmethod
    def _font(path: str, size: int) -> pygame.font.Font:
        try:
            return _StarFont(path, size)
        except Exception:
            return pygame.font.Font(None, size)

    @staticmethod
    def _silhouette(img: pygame.Surface) -> pygame.Surface:
        mask = pygame.mask.from_surface(img)
        return mask.to_surface(setcolor=(255, 255, 255, 255), unsetcolor=(0, 0, 0, 0))

    def _load_sound(self, filename: str):
        if not self.audio_ok:
            return _Silent()
        try:
            return pygame.mixer.Sound(str(S.SOUND_DIR / filename))
        except Exception:
            return _Silent()

    def play(self, name: str, volume: float = 1.0) -> None:
        snd = self.sounds.get(name)
        if snd is None:
            return
        try:
            snd.set_volume(volume)
            snd.play()
        except Exception:
            pass

    def toggle_music(self) -> None:
        self.music_on = not self.music_on
        if not (self.audio_ok and self._music_started):
            return
        try:
            if self.music_on:
                pygame.mixer.music.unpause()
            else:
                pygame.mixer.music.pause()
        except Exception:
            pass
