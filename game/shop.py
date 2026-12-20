"""Hangar rules: buying ships, upgrades and helper rockets.

Pure functions on a SaveData so they can be unit-tested without a window.
Each returns (ok, message).
"""
from __future__ import annotations

from .data import (
    HELPER_ORDER,
    HELPERS,
    SHIPS,
    UPGRADES,
    helper_unit_cost,
    helper_upgrade_cost,
    upgrade_cost,
)
from .save import SaveData

NOT_ENOUGH = "Not enough coins!"


def buy_ship(sd: SaveData, key: str) -> tuple[bool, str]:
    ship = SHIPS[key]
    if sd.owns_ship(key):
        return False, "Already owned."
    if not sd.spend(ship.cost):
        return False, NOT_ENOUGH
    sd.data["owned_ships"].append(key)
    sd.data["selected_ship"] = key
    return True, f"{ship.name} purchased and equipped!"


def select_ship(sd: SaveData, key: str) -> tuple[bool, str]:
    if not sd.owns_ship(key):
        return False, "Buy this ship first."
    sd.data["selected_ship"] = key
    return True, f"{SHIPS[key].name} equipped."


def next_upgrade_cost(sd: SaveData, key: str) -> int | None:
    up = UPGRADES[key]
    level = sd.upgrade_level(key)
    if level >= up.max_level:
        return None
    return upgrade_cost(up.base_cost, level)


def buy_upgrade(sd: SaveData, key: str) -> tuple[bool, str]:
    cost = next_upgrade_cost(sd, key)
    if cost is None:
        return False, "Already at max level."
    if not sd.spend(cost):
        return False, NOT_ENOUGH
    sd.data["upgrades"][key] += 1
    return True, f"{UPGRADES[key].name} upgraded!"


def next_helper_unit_cost(sd: SaveData, key: str) -> int | None:
    h = HELPERS[key]
    owned = sd.helper_count(key)
    if owned >= h.max_count:
        return None
    return helper_unit_cost(h, owned)


def buy_helper(sd: SaveData, key: str) -> tuple[bool, str]:
    cost = next_helper_unit_cost(sd, key)
    if cost is None:
        return False, "You own the maximum amount."
    if not sd.spend(cost):
        return False, NOT_ENOUGH
    sd.data["helpers"][key]["count"] += 1
    return True, f"{HELPERS[key].name} added!"


def next_helper_upgrade_cost(sd: SaveData, key: str) -> int | None:
    h = HELPERS[key]
    level = sd.helper_level(key)
    if level >= h.max_level:
        return None
    return helper_upgrade_cost(h, level)


def upgrade_helper(sd: SaveData, key: str) -> tuple[bool, str]:
    if sd.helper_count(key) == 0:
        return False, "Buy one first."
    cost = next_helper_upgrade_cost(sd, key)
    if cost is None:
        return False, "Already at max level."
    if not sd.spend(cost):
        return False, NOT_ENOUGH
    sd.data["helpers"][key]["level"] += 1
    return True, f"{HELPERS[key].name} upgraded to level {sd.helper_level(key)}!"


def loadout(sd: SaveData) -> list[tuple[str, int]]:
    """Helpers that will actually fly with the selected ship.

    Round-robin over helper types so a small ship gets a mix instead of three
    copies of one helper. Returns [(helper_key, level), ...].
    """
    slots = SHIPS[sd.data["selected_ship"]].helper_slots
    remaining = {k: sd.helper_count(k) for k in HELPER_ORDER}
    result: list[tuple[str, int]] = []
    while len(result) < slots and any(remaining.values()):
        for key in HELPER_ORDER:
            if remaining[key] > 0 and len(result) < slots:
                remaining[key] -= 1
                result.append((key, sd.helper_level(key)))
    return result


def total_helpers_owned(sd: SaveData) -> int:
    return sum(sd.helper_count(k) for k in HELPER_ORDER)
