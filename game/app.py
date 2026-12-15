"""Application shell: window, main loop, scene switching."""
from __future__ import annotations

from typing import Optional

import pygame

from game import settings as S

START_SCENES = ("menu", "controls", "coop2", "coop1", "versus", "versus_cpu")


class App:
    def __init__(self, seed: Optional[int] = None) -> None:
        pygame.init()
        try:
            pygame.mixer.init()
        except Exception:
            pass
        self.screen = pygame.display.set_mode((S.WIDTH, S.HEIGHT))
        pygame.display.set_caption(S.TITLE)
        self.clock = pygame.time.Clock()
        from game.assets import Assets
        self.assets = Assets()
        self.seed = seed
        self.running = True
        self.scene = None

    def change_scene(self, scene) -> None:
        self.scene = scene

    def quit(self) -> None:
        self.running = False

    def make_scene(self, name: str):
        if name not in START_SCENES:
            raise ValueError("unknown start_scene: %r" % (name,))
        if name == "menu":
            from game.scenes.menu import MenuScene
            return MenuScene(self)
        if name == "controls":
            from game.scenes.controls import ControlsScene
            return ControlsScene(self)
        from game.scenes.play import PlayScene
        return PlayScene(self, name)

    def loop(self, max_frames: Optional[int] = None, screenshot_path: Optional[str] = None) -> None:
        frames = 0
        while self.running:
            ms = self.clock.tick(S.FPS if max_frames is None else 0)
            if max_frames is None:
                dt = min(ms / 1000.0, 1.0 / 30.0)
            else:
                dt = 1.0 / S.FPS  # deterministic, fast headless runs
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    self.quit()
                elif event.type == pygame.KEYDOWN and event.key == pygame.K_m:
                    self.assets.toggle_music()
                elif self.scene is not None:
                    self.scene.handle_event(event)
            if not self.running:
                break
            self.scene.update(dt)
            self.scene.draw(self.screen)
            pygame.display.flip()
            frames += 1
            if max_frames is not None and frames >= max_frames:
                if screenshot_path:
                    pygame.image.save(self.screen, screenshot_path)
                break


def run(max_frames: Optional[int] = None, start_scene: str = "menu",
        random_input_seed: Optional[int] = None, screenshot_path: Optional[str] = None) -> None:
    from game import draw
    draw.reset_caches()
    app = App(seed=random_input_seed)
    try:
        app.change_scene(app.make_scene(start_scene))
        app.loop(max_frames, screenshot_path)
    finally:
        draw.reset_caches()
        pygame.quit()
