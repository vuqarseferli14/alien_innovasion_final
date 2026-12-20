"""Static game data: ships, ammo, helpers, upgrades, buffs, enemies, bosses.

All balance numbers live here so they are easy to tweak.
"""
from __future__ import annotations

from dataclasses import dataclass

from . import constants as C

Color = tuple[int, int, int]


# --------------------------------------------------------------------------- ammo
@dataclass(frozen=True)
class AmmoType:
    key: str
    name: str
    description: str
    damage: float
    speed: float
    cooldown: float
    max_on_screen: int  # how many shots may be in flight at once
    pattern: str  # single | spread | pierce | homing
    pierce: int
    color: Color


AMMO: dict[str, AmmoType] = {
    "pulse": AmmoType(
        "pulse", "Pulse Cannon", "Reliable single shots. Only 3 can be in flight.",
        1.0, 720.0, 0.26, 3, "single", 0, C.CYAN),
    "spread": AmmoType(
        "spread", "Scatter Blaster", "Fires a 3-way fan. Up to 6 shots in flight.",
        1.0, 640.0, 0.40, 6, "spread", 0, (120, 255, 210)),
    "plasma": AmmoType(
        "plasma", "Plasma Lance", "Slow heavy bolts that pierce 3 aliens.",
        2.5, 560.0, 0.55, 3, "pierce", 2, (170, 140, 255)),
    "homing": AmmoType(
        "homing", "Seeker Missiles", "Missiles that curve toward the nearest alien.",
        2.0, 430.0, 0.50, 4, "homing", 0, (255, 170, 80)),
}


# --------------------------------------------------------------------------- ships
@dataclass(frozen=True)
class ShipType:
    key: str
    name: str
    description: str
    cost: int
    ammo: str
    max_hp: int
    speed: float
    helper_slots: int
    color: Color
    accent: Color


SHIPS: dict[str, ShipType] = {
    "starling": ShipType(
        "starling", "Starling", "Balanced fighter. A great first ship.",
        0, "pulse", 3, 340.0, 2, (40, 100, 230), (150, 215, 255)),
    "viper": ShipType(
        "viper", "Viper", "Fast and agile. Fires a 3-way scatter.",
        400, "spread", 3, 410.0, 3, (30, 150, 200), (140, 255, 230)),
    "titan": ShipType(
        "titan", "Titan", "Heavy hull, piercing plasma, 4 helper slots.",
        900, "plasma", 5, 280.0, 4, (60, 70, 190), (180, 170, 255)),
    "specter": ShipType(
        "specter", "Specter", "Stealth interceptor with homing missiles.",
        1600, "homing", 4, 365.0, 4, (20, 40, 110), (255, 190, 110)),
}
SHIP_ORDER = ["starling", "viper", "titan", "specter"]


# --------------------------------------------------------------------------- helpers
@dataclass(frozen=True)
class HelperType:
    key: str
    name: str
    description: str
    unit_cost: int  # cost of the first unit; each extra unit costs more
    upgrade_cost: int  # base cost per level
    max_level: int
    max_count: int
    color: Color
    cooldown: float  # seconds between shots (or shield recharge time)
    damage: float


HELPERS: dict[str, HelperType] = {
    "gun": HelperType(
        "gun", "Mini Gunner", "Orbiting rocket firing straight shots.",
        250, 200, 5, 3, C.CYAN, 0.80, 0.7),
    "missile": HelperType(
        "missile", "Mini Missile", "Orbiting rocket firing homing missiles.",
        450, 350, 5, 3, C.ORANGE, 1.60, 1.6),
    "shield": HelperType(
        "shield", "Guard Drone", "Shoots down enemy bullets, then recharges.",
        500, 400, 5, 3, (110, 255, 190), 7.0, 0.0),
}
HELPER_ORDER = ["gun", "missile", "shield"]


def helper_damage(h: HelperType, level: int) -> float:
    return h.damage * (1 + 0.35 * (level - 1))


def helper_cooldown(h: HelperType, level: int) -> float:
    if h.key == "shield":  # recharge time gets shorter
        return max(1.8, h.cooldown - 1.1 * (level - 1))
    return h.cooldown / (1 + 0.18 * (level - 1))


def helper_unit_cost(h: HelperType, owned: int) -> int:
    return h.unit_cost * (1 + owned)


def helper_upgrade_cost(h: HelperType, level: int) -> int:
    return h.upgrade_cost * level


# --------------------------------------------------------------------------- upgrades
@dataclass(frozen=True)
class UpgradeType:
    key: str
    name: str
    description: str
    base_cost: int
    max_level: int


UPGRADES: dict[str, UpgradeType] = {
    "hull": UpgradeType("hull", "Reinforced Hull", "+1 max hit point per level.", 150, 5),
    "engine": UpgradeType("engine", "Ion Engines", "+6% ship speed per level.", 120, 5),
    "cannon": UpgradeType("cannon", "Overcharged Cannon", "+20% shot damage per level.", 200, 5),
    "clip": UpgradeType("clip", "Extended Clip", "+1 shot allowed in flight per level.", 300, 3),
    "magnet": UpgradeType("magnet", "Coin Magnet", "Pulls coins in from farther away.", 100, 5),
}
UPGRADE_ORDER = ["hull", "engine", "cannon", "clip", "magnet"]


def upgrade_cost(base: int, level: int) -> int:
    """Cost to go from `level` to `level + 1`."""
    return int(round(base * (1 + 0.9 * level) / 5.0)) * 5


# --------------------------------------------------------------------------- buffs
@dataclass(frozen=True)
class BuffType:
    key: str
    name: str
    description: str
    duration: float  # 0 = instant
    color: Color
    glyph: str
    weight: int  # drop weight


BUFFS: dict[str, BuffType] = {
    "shield": BuffType("shield", "SHIELD", "Blocks all damage", 7.0, C.CYAN, "S", 12),
    "rapid": BuffType("rapid", "RAPID FIRE", "Double fire rate", 8.0, (255, 230, 90), "R", 14),
    "power": BuffType("power", "POWER", "Double damage", 8.0, (255, 110, 110), "P", 14),
    "triple": BuffType("triple", "TRIPLE SHOT", "Extra side shots", 9.0, (140, 255, 160), "3", 12),
    "ammo": BuffType("ammo", "AMMO+", "+3 shots in flight", 10.0, (255, 170, 80), "A", 10),
    "magnet": BuffType("magnet", "MAGNET", "Pulls in coins", 10.0, (190, 150, 255), "M", 10),
    "drive": BuffType("drive", "HELPER DRIVE", "Helpers fire 2x faster", 9.0, (90, 220, 255), "H", 10),
    "repair": BuffType("repair", "REPAIR", "+1 hit point", 0.0, (255, 120, 170), "+", 8),
    "nova": BuffType("nova", "NOVA", "Clears the screen", 0.0, (255, 255, 255), "N", 6),
}


# --------------------------------------------------------------------------- aliens
@dataclass(frozen=True)
class AlienType:
    key: str
    name: str
    hp: int
    score: int
    coins: int
    radius: int
    fire: float  # shooting weight (0 = never shoots)
    color: Color
    bubble_chance: float


ALIENS: dict[str, AlienType] = {
    "drone": AlienType("drone", "Drone", 1, 10, 1, 16, 0.0, (110, 240, 150), 0.12),
    "shooter": AlienType("shooter", "Shooter", 2, 25, 2, 17, 1.0, (255, 120, 200), 0.18),
    "tank": AlienType("tank", "Tank", 4, 50, 4, 22, 0.8, (255, 160, 70), 0.30),
    "minion": AlienType("minion", "Minion", 1, 5, 1, 12, 0.0, (210, 150, 255), 0.05),
}


# --------------------------------------------------------------------------- bosses
@dataclass(frozen=True)
class BossType:
    key: str
    name: str
    title: str
    color: Color
    accent: Color
    radius: int


BOSSES: list[BossType] = [
    BossType("warden", "THE WARDEN", "Gatekeeper of the Swarm", (60, 120, 230), (150, 220, 255), 70),
    BossType("queen", "HIVE QUEEN", "Mother of a thousand drones", (150, 70, 210), (240, 150, 255), 72),
    BossType("devourer", "THE DEVOURER", "Hunger with a body", (210, 70, 90), (255, 190, 150), 76),
    BossType("core", "THE CORE", "Heart of the Swarm", (30, 90, 255), (230, 245, 255), 80),
]


def is_boss_level(level: int) -> bool:
    return level > 0 and level % C.BOSS_EVERY == 0


def boss_for_level(level: int) -> tuple[BossType, int]:
    """Returns (boss type, tier). Tier grows by one with every boss."""
    tier = level // C.BOSS_EVERY
    return BOSSES[(tier - 1) % len(BOSSES)], tier
