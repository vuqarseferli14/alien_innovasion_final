"""Global constants: window size, colour palette, gameplay tuning."""
from __future__ import annotations

TITLE = "Alien Defender"
VERSION = "1.0.0"
WIDTH, HEIGHT = 960, 720
FPS = 60

# --- Palette: blue & black -------------------------------------------------
BLACK = (3, 5, 12)
NAVY = (6, 12, 34)
DEEP_BLUE = (12, 32, 88)
MID_BLUE = (24, 72, 190)
BLUE = (40, 120, 255)
CYAN = (90, 210, 255)
ICE = (205, 236, 255)
WHITE = (255, 255, 255)
GOLD = (255, 205, 70)
RED = (255, 80, 90)
GREEN = (90, 235, 150)
ORANGE = (255, 150, 60)
PURPLE = (180, 110, 255)
GREY = (120, 135, 160)

# --- Gameplay --------------------------------------------------------------
# The player may roam in the lower ~55 % of the screen (forward / backward).
PLAYER_TOP = int(HEIGHT * 0.45)
PLAYER_BOTTOM = HEIGHT - 40
PLAYER_ACCEL = 2400.0
DASH_TIME = 0.18
DASH_COOLDOWN = 1.4
DASH_SPEED_MULT = 3.0
HIT_INVULN = 1.6

BOSS_EVERY = 5
FINAL_STORY_LEVEL = 20  # beating this boss ends the story; endless mode follows
