"""Level design: how each wave (or boss) is built."""
from __future__ import annotations

from dataclasses import dataclass

from .data import boss_for_level, is_boss_level


@dataclass(frozen=True)
class LevelConfig:
    level: int
    boss: bool
    rows: int
    cols: int
    row_types: tuple[str, ...]
    speed: float  # formation speed px/s
    bullet_speed: float
    max_enemy_bullets: int
    hp_bonus: int
    dive_interval: float  # seconds between dive attacks (0 = no dives)
    boss_key: str | None = None
    boss_tier: int = 0


def row_types(level: int, rows: int) -> tuple[str, ...]:
    types: list[str] = []
    shooter_rows = (rows + 1) // 2
    for r in range(rows):
        if level >= 4 and r == 0:
            types.append("tank")
        elif level >= 2 and r < shooter_rows:
            types.append("shooter")
        else:
            types.append("drone")
    return tuple(types)


def level_config(level: int) -> LevelConfig:
    level = max(1, level)
    if is_boss_level(level):
        boss, tier = boss_for_level(level)
        return LevelConfig(
            level=level, boss=True, rows=0, cols=0, row_types=(),
            speed=0.0, bullet_speed=min(220 + 6 * level, 330),
            max_enemy_bullets=40, hp_bonus=0, dive_interval=0.0,
            boss_key=boss.key, boss_tier=tier,
        )
    rows = min(2 + level // 3, 5)
    cols = min(5 + level // 2, 10)
    return LevelConfig(
        level=level, boss=False, rows=rows, cols=cols, row_types=row_types(level, rows),
        speed=min(38 + 5 * level, 150), bullet_speed=min(200 + 9 * level, 380),
        max_enemy_bullets=min(4 + level // 2, 16), hp_bonus=level // 6,
        dive_interval=0.0 if level < 3 else max(1.8, 6.0 - 0.25 * level),
    )


def boss_hp(level: int) -> float:
    _, tier = boss_for_level(level)
    return 45.0 + 30.0 * tier


def clear_bonus(level: int) -> int:
    bonus = 10 + 2 * level
    return bonus * 5 if is_boss_level(level) else bonus
