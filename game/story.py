"""The story of Alien Defender, told in short chapters."""
from __future__ import annotations

from dataclasses import dataclass

Page = tuple[str, str]  # (title, body)


@dataclass(frozen=True)
class Chapter:
    key: str
    name: str
    unlock_level: int  # chapter is unlocked once the player has reached this level
    pages: list[Page]


CHAPTERS: list[Chapter] = [
    Chapter("intro", "Chapter 1 - The Last Signal", 1, [
        ("YEAR 2147",
         "Humanity had just reached the edge of the Solar System when the signals began: "
         "a pulse from the dark beyond Neptune. Patient. Repeating. Hungry."),
        ("THE ZHORG SWARM",
         "They came without warning. In a single night the orbital shield fell silent and "
         "the Zhorg Swarm began its descent. Cities went dark. The fleet was gone."),
        ("BLUE SQUADRON",
         "You are the last pilot of Blue Squadron, aboard the station Aegis. One ship, a few "
         "drones, and a single order:\n\nHold the line. Defend Earth."),
    ]),
    Chapter("warden", "Chapter 2 - The Warden Falls", 6, [
        ("THE WARDEN FALLS",
         "The Warden guarded the Swarm's gateway for a thousand years. Now it burns above Earth, "
         "and its wreck carries a star map."),
        ("A NEW HEADING",
         "The map points deep into the Kuiper Belt. Something out there is giving the orders - "
         "something that breeds. Aegis command wants you to push forward."),
    ]),
    Chapter("queen", "Chapter 3 - The Hive Queen", 11, [
        ("THE HIVE QUEEN",
         "When the Queen died, every Zhorg ship in range shrieked at once. For the first time, "
         "the Swarm hesitated."),
        ("LOUDER",
         "But the signal grows louder, and it is not coming from the Queen. It comes from "
         "something older. Something that eats stars before it eats ships."),
    ]),
    Chapter("devourer", "Chapter 4 - The Devourer", 16, [
        ("THE DEVOURER",
         "The Swarm's hunger, given a body. Your helpers' drives are scorched and your hull is "
         "scarred - but the Devourer is gone."),
        ("THE CORE",
         "With it gone, the signal finally has a source you can see: the Core, a living reactor "
         "at the heart of the Swarm. One last fight. Everything you have."),
    ]),
    Chapter("ending", "Chapter 5 - Dawn Over Earth", 21, [
        ("DAWN OVER EARTH",
         "The Core cracks and goes quiet. Across the planet, the orbital shield flickers back to "
         "life, and the first sunrise in months touches the cities."),
        ("BLUE SQUADRON, STAND TALL",
         "You are no longer alone - new pilots are already launching from Aegis. But far out in "
         "the dark, the hum has not fully stopped. Others are listening."),
        ("ENDLESS MODE",
         "The fight is never over. Bosses will keep returning, stronger each time. "
         "How far can you go, Commander?"),
    ]),
]

BOSS_CHAPTER = {5: "warden", 10: "queen", 15: "devourer", 20: "ending"}

BOSS_TAUNTS = {
    "warden": "You will not pass the gate.",
    "queen": "My children... feast.",
    "devourer": "HUNGER. HUNGER. HUNGER.",
    "core": "The Swarm is eternal.",
}


def chapter_by_key(key: str) -> Chapter:
    return next(c for c in CHAPTERS if c.key == key)


def unlocked_chapters(best_level: int) -> list[Chapter]:
    return [c for c in CHAPTERS if best_level >= c.unlock_level]


def chapter_after_boss(level: int) -> Chapter | None:
    key = BOSS_CHAPTER.get(level)
    return chapter_by_key(key) if key else None
