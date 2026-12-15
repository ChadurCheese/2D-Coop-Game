# Dual of the Fates V2

A fast local-multiplayer 2D space shooter built with Python and pygame. Team up against escalating waves and a boss, or duel a friend (or the CPU) in best-of-three rounds.

> Best played with a friend on the same keyboard.

## Modes

| Mode | Players | Description |
|---|---|---|
| Co-op (2P) | 2 | Survive endless waves together. Shared team lives, revive your partner, boss every 5 waves. |
| Solo Survival | 1 | The co-op campaign for one pilot, with enemy and boss health scaled for a single ship. |
| Versus (2P) | 2 | Split arena with a central wall. First to win 2 rounds takes the match. |
| Versus CPU | 1 | The same duel against a computer-controlled opponent. |

## Features

- Wave director with three enemy types and a Nullwarden boss every 5 waves (two attack phases)
- Score combos with a multiplier up to x4, wave-clear bonuses and saved high scores
- Power-ups dropped by enemies (co-op) or spawning mirrored on both sides (versus)
- Dash with brief invulnerability, hit flashes, shields, screen shake and particle effects
- Down-and-revive system: a downed pilot bleeds out unless their partner stays close
- Pause menu, controls screen, results screen, music toggle
- All new visuals are drawn procedurally with pygame primitives; no extra image files

## Controls

| Action | Player 1 | Player 2 |
|---|---|---|
| Move | `W` `A` `S` `D` | Arrow keys |
| Fire | `V` or `Space` | Numpad `0` or `/` |
| Dash | `B` or `Left Shift` | Numpad `1` or `.` |

Laptop and Mac keyboards without a numpad: Player 2 can use `/` to fire and `.` to dash.

| Global key | Effect |
|---|---|
| `Esc` / `P` | Pause (in the menu, `Esc` quits) |
| `M` | Toggle music |
| `W`/`S` or Up/Down, `Enter` | Navigate menus |

## Power-ups

| Icon | Name | Effect |
|---|---|---|
| S | Shield | Absorbs all damage for 6 seconds |
| T | Triple shot | Fires a three-bullet spread for 8 seconds |
| R | Rapid fire | Halves the fire cooldown for 8 seconds |
| + | Repair | Restores 4 health |

Collecting the same timed power-up again refreshes its timer.

## Enemies

| Enemy | Behaviour |
|---|---|
| Skitter | Fast, weaving swarm drone. Unarmed. |
| Lancer | Parks on the right edge, patrols vertically and fires aimed shots. |
| Rammer | Winds up (blinking), then charges and steers into a pilot. |
| Nullwarden | Boss with a bullet-fan attack; enrages at half health with wider fans and aimed bursts. |

## Running the game

Requires Python 3.9 or newer.

**Easiest:** double-click `play.command` in Finder, or run it from a terminal (from any folder):

```bash
./play.command
```

The first launch creates a local `.venv` and installs pygame (needs internet once). Later launches start straight away.

**Manual setup** (run these inside the `2D-Coop-Game` folder):

```bash
cd 2D-Coop-Game
python3 -m venv .venv
.venv/bin/python -m pip install --upgrade pip
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python main.py
```

If no `pygame` wheel is available for your platform, `pygame-ce` is a drop-in replacement (the import name is still `pygame`).

## Tests

The suite runs headless:

```bash
SDL_VIDEODRIVER=dummy SDL_AUDIODRIVER=dummy .venv/bin/python -m pytest -q
```

A quick headless smoke run that saves a screenshot:

```bash
SDL_VIDEODRIVER=dummy SDL_AUDIODRIVER=dummy .venv/bin/python -c \
  "from game.app import run; run(max_frames=600, start_scene='coop2', random_input_seed=1, screenshot_path='/tmp/shot.png')"
```

## Project structure

```
main.py              entry point
game/
  settings.py        constants and tuning values
  highscore.py       high-score file handling
  app.py             window, main loop, scene switching
  assets.py          images, fonts, sounds
  input.py           key bindings, seeded random input for tests
  fx.py              particles, screen shake, starfield, banners
  draw.py            procedural drawing of ships, enemies, bullets
  hud.py             heads-up display
  logic/             pure-Python simulation (no pygame)
    entities.py combat.py enemies.py waves.py scoring.py coop.py versus.py
  scenes/            menu, controls, play, pause, results
tests/               pytest suite
Assets/              sprites, font, sounds
```

## Credits

The original sprite, font and sound assets in `Assets/` were supplied by the project author. Everything else (code and procedural graphics) is part of this project.
