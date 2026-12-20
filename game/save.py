"""Persistent save data (JSON in the user's home folder)."""
from __future__ import annotations

import copy
import json
import os
from pathlib import Path
from typing import Any

from .data import HELPERS, UPGRADES

DEFAULTS: dict[str, Any] = {
    "version": 1,
    "coins": 0,
    "level": 1,
    "best_level": 1,
    "best_score": 0,
    "selected_ship": "starling",
    "owned_ships": ["starling"],
    "upgrades": {k: 0 for k in UPGRADES},
    "helpers": {
        "gun": {"count": 1, "level": 1},
        "missile": {"count": 0, "level": 1},
        "shield": {"count": 0, "level": 1},
    },
    "story_seen": [],
    "stats": {"kills": 0, "bosses": 0, "runs": 0, "coins_earned": 0},
    "settings": {
        "music_volume": 0.6,
        "sfx_volume": 0.8,
        "mute": False,
        "shake": True,
        "fullscreen": False,
        "show_fps": False,
    },
}


def save_dir() -> Path:
    env = os.environ.get("ALIEN_DEFENDER_SAVE_DIR")
    return Path(env) if env else Path.home() / ".alien_defender"


def _merge(defaults: dict, loaded: dict) -> dict:
    """Deep-merge `loaded` over `defaults` so old saves gain new keys."""
    out = copy.deepcopy(defaults)
    for key, value in loaded.items():
        if isinstance(value, dict) and isinstance(out.get(key), dict):
            out[key] = _merge(out[key], value)
        else:
            out[key] = value
    return out


class SaveData:
    def __init__(self, path: Path | None = None) -> None:
        self.path = Path(path) if path else save_dir() / "save.json"
        self.data: dict[str, Any] = copy.deepcopy(DEFAULTS)

    # ---------------------------------------------------------------- io
    def load(self) -> None:
        try:
            raw = json.loads(self.path.read_text(encoding="utf-8"))
            if not isinstance(raw, dict):
                raise ValueError("save is not an object")
            self.data = _merge(DEFAULTS, raw)
        except FileNotFoundError:
            self.data = copy.deepcopy(DEFAULTS)
        except (ValueError, OSError):
            # Corrupt file: keep a backup and start fresh.
            try:
                self.path.replace(self.path.with_suffix(".corrupt"))
            except OSError:
                pass
            self.data = copy.deepcopy(DEFAULTS)
        self._sanitize()

    def save(self) -> None:
        try:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            tmp = self.path.with_suffix(".tmp")
            tmp.write_text(json.dumps(self.data, indent=2), encoding="utf-8")
            os.replace(tmp, self.path)
        except OSError:
            pass  # never crash the game over a failed save

    def _sanitize(self) -> None:
        d = self.data
        d["coins"] = max(0, int(d["coins"]))
        d["level"] = max(1, int(d["level"]))
        if d["selected_ship"] not in d["owned_ships"]:
            d["selected_ship"] = "starling"
        if "starling" not in d["owned_ships"]:
            d["owned_ships"].append("starling")
        for key in HELPERS:
            d["helpers"].setdefault(key, {"count": 0, "level": 1})

    def reset_progress(self) -> None:
        """Wipe progress but keep the user's settings."""
        # Keep the *same* settings dict object: Audio and the settings screen hold a reference to it.
        settings = self.data["settings"]
        kept = copy.deepcopy(settings)
        self.data = copy.deepcopy(DEFAULTS)
        settings.clear()
        settings.update(kept)
        self.data["settings"] = settings
        self.save()

    # ------------------------------------------------------------ helpers
    @property
    def settings(self) -> dict[str, Any]:
        return self.data["settings"]

    @property
    def coins(self) -> int:
        return self.data["coins"]

    @property
    def level(self) -> int:
        return self.data["level"]

    def add_coins(self, amount: int) -> None:
        self.data["coins"] += int(amount)
        if amount > 0:
            self.data["stats"]["coins_earned"] += int(amount)

    def spend(self, amount: int) -> bool:
        if self.data["coins"] < amount:
            return False
        self.data["coins"] -= amount
        return True

    def upgrade_level(self, key: str) -> int:
        return self.data["upgrades"].get(key, 0)

    def owns_ship(self, key: str) -> bool:
        return key in self.data["owned_ships"]

    def helper_count(self, key: str) -> int:
        return self.data["helpers"][key]["count"]

    def helper_level(self, key: str) -> int:
        return self.data["helpers"][key]["level"]

    def mark_story_seen(self, key: str) -> None:
        if key not in self.data["story_seen"]:
            self.data["story_seen"].append(key)
