from __future__ import annotations

import pytest

pygame = pytest.importorskip("pygame")

from game.logic.coop import CoopWorld
from game.logic.entities import InputState
from game.logic.versus import VersusWorld
from game import settings as S


def key(k):
    return pygame.event.Event(pygame.KEYDOWN, key=k, mod=0, unicode="", scancode=0)


@pytest.fixture
def app(tmp_path, monkeypatch):
    from game import highscore
    monkeypatch.setattr(highscore, "HIGHSCORE_PATH", tmp_path / "hs.json")
    from game.app import App
    a = App(seed=3)
    yield a
    pygame.quit()


def step(app, n=1):
    for _ in range(n):
        app.scene.update(1 / 60)
        app.scene.draw(app.screen)


def send(app, k):
    app.scene.handle_event(key(k))


def test_menu_to_each_mode_pause_restart_menu(app):
    from game.scenes.menu import MenuScene
    from game.scenes.play import PlayScene
    from game.scenes.pause import PauseScene
    for idx in range(4):
        app.change_scene(MenuScene(app))
        for _ in range(idx):
            send(app, pygame.K_DOWN)
        send(app, pygame.K_RETURN)
        assert isinstance(app.scene, PlayScene)
        step(app, 30)
        play = app.scene
        send(app, pygame.K_ESCAPE)
        assert isinstance(app.scene, PauseScene)
        step(app, 3)
        send(app, pygame.K_ESCAPE)
        assert app.scene is play
        send(app, pygame.K_p)
        assert isinstance(app.scene, PauseScene)
        send(app, pygame.K_DOWN)
        send(app, pygame.K_RETURN)  # restart
        assert isinstance(app.scene, PlayScene) and app.scene is not play
        assert app.scene.mode == play.mode
        step(app, 10)
        send(app, pygame.K_ESCAPE)
        send(app, pygame.K_DOWN)
        send(app, pygame.K_DOWN)
        send(app, pygame.K_RETURN)  # main menu
        assert isinstance(app.scene, MenuScene)
        step(app, 5)


def test_menu_controls_and_quit(app):
    from game.scenes.menu import MenuScene
    from game.scenes.controls import ControlsScene
    app.change_scene(MenuScene(app))
    for _ in range(4):
        send(app, pygame.K_DOWN)
    send(app, pygame.K_RETURN)
    assert isinstance(app.scene, ControlsScene)
    step(app, 5)
    send(app, pygame.K_ESCAPE)
    assert isinstance(app.scene, MenuScene)
    send(app, pygame.K_ESCAPE)
    assert not app.running


def test_coop_game_over_to_results_restart_and_menu(app):
    from game.scenes.play import PlayScene
    from game.scenes.results import ResultsScene
    from game.scenes.menu import MenuScene
    app.change_scene(PlayScene(app, "coop1"))
    w = app.scene.world
    w.lives = 0
    w.players[0].hp = 0
    w.players[0].state = "downed"
    w.players[0].down_timer = 0.01
    step(app, 5)
    assert w.is_over
    step(app, 130)
    assert isinstance(app.scene, ResultsScene)
    step(app, 5)
    send(app, pygame.K_RETURN)
    assert isinstance(app.scene, PlayScene)
    app.scene.world.lives = 0
    app.scene.world.players[0].state = "dead"
    step(app, 200)
    assert isinstance(app.scene, ResultsScene)
    send(app, pygame.K_ESCAPE)
    assert isinstance(app.scene, MenuScene)


def test_run_repeatedly():
    from game.app import run
    for _ in range(3):
        run(max_frames=20, start_scene="versus", random_input_seed=2)
        run(max_frames=20, start_scene="menu")


def test_versus_cpu_full_match_to_results(app):
    from game.scenes.play import PlayScene
    from game.scenes.results import ResultsScene
    app.change_scene(PlayScene(app, "versus_cpu"))
    w = app.scene.world
    for _ in range(60 * 90):
        if isinstance(app.scene, ResultsScene):
            break
        step(app)
        if isinstance(app.scene, PlayScene) and w.state == "fight":
            # speed up: knock the human out
            w.players[0].hp = 0
    assert isinstance(app.scene, ResultsScene)
    r = app.scene.results
    assert r["winner"] in (0, 1) and r["mode"] == "versus"
    step(app, 10)


def test_versus_world_fair_match_cpu_vs_idle():
    w = VersusWorld(vs_cpu=True, seed=5)
    idle = [InputState(), InputState()]
    for _ in range(60 * 180):
        w.update(1 / 60, idle)
        w.drain_events()
        if w.is_over:
            break
    assert w.is_over
    assert w.results()["winner"] in (0, 1)


@pytest.mark.parametrize("n", [1, 2])
def test_coop_many_waves_incl_boss_random_inputs(n):
    from game.input import RandomInput
    w = CoopWorld(n, seed=11)
    ri = RandomInput(4)
    seen = set()
    # keep players alive to push through waves
    for _ in range(60 * 60 * 6):
        for p in w.players:
            if p.alive:
                p.hp = p.max_hp
        w.update(1 / 60, [ri.read(i, 1 / 60) for i in range(n)])
        for ev in w.drain_events():
            seen.add(ev.kind)
            if ev.kind == "wave_start" and ev.data["wave"] > 6:
                break
        if w.wave > 6:
            break
    assert w.wave >= 5
    assert "boss_spawn" in seen
    assert not w.is_over


def test_coop_boss_killable_and_phase_event():
    w = CoopWorld(2, seed=1)
    b = w.spawn_enemy("warden", 600, 200)
    b.hp = b.max_hp // 2
    w.update(1 / 60, [InputState(), InputState()])
    kinds = [e.kind for e in w.drain_events()]
    assert "boss_phase" in kinds
    b.hp = 1
    b.x, b.y = 300, 200
    w.players[0].x, w.players[0].y = 100, 200
    for _ in range(120):
        for p in w.players:
            p.hp = p.max_hp
        w.update(1 / 60, [InputState(fire=True), InputState()])
        if not b.alive:
            break
    assert not b.alive
    assert w.boss is None


def test_event_contract_keys():
    w = CoopWorld(2, seed=2)
    from game.input import RandomInput
    ri = RandomInput(2)
    evs = []
    for _ in range(60 * 40):
        w.update(1 / 60, [ri.read(0, 1 / 60), ri.read(1, 1 / 60)])
        evs += w.drain_events()
    for e in evs:
        if e.kind == "enemy_killed":
            assert {"kind", "points", "boss"} <= set(e.data)
        if e.kind == "wave_start":
            assert {"wave", "boss"} <= set(e.data)
        if e.kind == "wave_clear":
            assert {"wave", "bonus"} <= set(e.data)
        if e.kind == "player_hit":
            assert "shielded" in e.data
        if e.kind == "powerup_pickup":
            assert "kind" in e.data


def test_run_repeatedly_controls_scene_font_cache():
    # Regression: module-level font cache in game.draw survives pygame.quit()
    # and a stale Font is used by the next run() (segfault / "font not initialized").
    from game.app import run
    for _ in range(3):
        run(max_frames=5, start_scene="controls", random_input_seed=1)
