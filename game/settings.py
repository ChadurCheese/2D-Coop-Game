"""Shared constants. No pygame imports."""
from __future__ import annotations

from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
ASSET_DIR = ROOT_DIR / "Assets"
SOUND_DIR = ASSET_DIR / "soundfx"
HIGHSCORE_PATH = ROOT_DIR / "highscores.json"

WIDTH, HEIGHT = 960, 540
FPS = 60
TITLE = "Dual of the Fates V2"
HUD_HEIGHT = 44
PLAY_TOP = HUD_HEIGHT
PLAY_BOTTOM = HEIGHT
SHIP_W, SHIP_H = 60, 45
PLAYER_SPEED = 300.0
PLAYER_MAX_HP_COOP = 10
PLAYER_MAX_HP_VERSUS = 12
FIRE_COOLDOWN = 0.25
RAPID_COOLDOWN_MULT = 0.5
BULLET_SPEED = 600.0
BULLET_W, BULLET_H = 12, 4
BULLET_DAMAGE = 1
TRIPLE_SPREAD_VY = 120.0
DASH_SPEED = 900.0
DASH_TIME = 0.15
DASH_COOLDOWN = 1.2
COOP_HIT_INVULN = 0.5
VERSUS_HIT_INVULN = 0.0
RESPAWN_INVULN = 2.0
HIT_FLASH_TIME = 0.12
POWERUP_KINDS = ("shield", "triple", "rapid", "heal")
POWERUP_DURATION = {"shield": 6.0, "triple": 8.0, "rapid": 8.0}
HEAL_AMOUNT = 4
POWERUP_SIZE = 22
POWERUP_LIFETIME = 9.0
POWERUP_BLINK_TIME = 2.0
POWERUP_DRIFT_SPEED = 60.0
COOP_DROP_CHANCE = 0.12
VERSUS_POWERUP_INTERVAL = 10.0
TEAM_LIVES = 3
REVIVE_RADIUS = 70.0
REVIVE_TIME = 1.5
BLEED_OUT_TIME = 8.0
COOP_PLAYER_MAX_X = int(WIDTH * 0.55)
FIRST_WAVE_DELAY = 1.5
INTERMISSION_TIME = 2.5
BOSS_EVERY = 5
WAVE_CLEAR_BONUS = 250
COMBO_WINDOW = 2.0
COMBO_STEP = 5
MAX_MULTIPLIER = 4
ENEMY_BULLET_SPEED = 300.0
BOSS_BULLET_SPEED = 260.0
ENEMY_BULLET_SIZE = 8
ENEMY_BULLET_DAMAGE = 1
ENEMY_STATS = {
    "skitter": {"w": 34, "h": 26, "hp": 2, "speed": 170.0, "points": 100, "contact": 2, "fire_interval": 0.0},
    "lancer": {"w": 46, "h": 34, "hp": 5, "speed": 120.0, "points": 250, "contact": 2, "fire_interval": 1.8},
    "rammer": {"w": 38, "h": 30, "hp": 3, "speed": 220.0, "points": 150, "contact": 3, "fire_interval": 0.0},
    "warden": {"w": 150, "h": 130, "hp": 80, "speed": 60.0, "points": 3000, "contact": 4, "fire_interval": 1.2},
}
ENEMY_DISPLAY_NAMES = {"skitter": "Skitter", "lancer": "Lancer", "rammer": "Rammer", "warden": "Nullwarden"}
RAMMER_WINDUP = 0.6
WALL_W = 10
VERSUS_ROUNDS_TO_WIN = 2
ROUND_COUNTDOWN = 2.0
ROUND_OVER_TIME = 2.5
WHITE = (255, 255, 255)
BLACK = (0, 0, 0)
P1_COLOR = (90, 230, 130)
P2_COLOR = (255, 90, 90)
ENEMY_BULLET_COLOR = (255, 170, 60)
HUD_BG = (10, 12, 24)
TEXT_DIM = (150, 160, 190)
ACCENT = (255, 220, 80)
POWERUP_COLORS = {"shield": (80, 200, 255), "triple": (255, 230, 80), "rapid": (255, 140, 40), "heal": (90, 240, 120)}
ENEMY_COLORS = {"skitter": (200, 90, 255), "lancer": (255, 150, 60), "rammer": (255, 70, 70), "warden": (60, 200, 190)}
