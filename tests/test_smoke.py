from __future__ import annotations

import pytest

pytest.importorskip("pygame")

SCENES = ["menu", "controls", "coop2", "coop1", "versus", "versus_cpu"]


@pytest.mark.parametrize("scene", SCENES)
def test_scene_runs(scene):
    from game.app import run
    run(max_frames=180, start_scene=scene, random_input_seed=1)


def test_screenshot(tmp_path):
    from game.app import run
    out = tmp_path / "s.png"
    run(max_frames=60, start_scene="coop2", random_input_seed=1, screenshot_path=str(out))
    assert out.exists()
