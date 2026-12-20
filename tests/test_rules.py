"""Pure-logic tests: save file, shop, levels, data tables."""
import json

from game import constants as C
from game import data, levels, shop, story
from game.save import SaveData


def test_new_save_defaults(save):
    assert save.coins == 0 and save.level == 1
    assert save.data["selected_ship"] == "starling"
    assert save.helper_count("gun") == 1


def test_save_roundtrip(tmp_path):
    sd = SaveData(tmp_path / "s.json")
    sd.load()
    sd.add_coins(123)
    sd.data["level"] = 7
    sd.save()
    again = SaveData(tmp_path / "s.json")
    again.load()
    assert again.coins == 123 and again.level == 7


def test_old_save_gains_new_keys(tmp_path):
    p = tmp_path / "s.json"
    p.write_text(json.dumps({"coins": 5, "settings": {"mute": True}}))
    sd = SaveData(p)
    sd.load()
    assert sd.coins == 5
    assert sd.settings["mute"] is True
    assert "music_volume" in sd.settings  # filled from defaults


def test_corrupt_save_is_survivable(tmp_path):
    p = tmp_path / "s.json"
    p.write_text("{not json")
    sd = SaveData(p)
    sd.load()
    assert sd.coins == 0
    assert p.with_suffix(".corrupt").exists()


def test_reset_keeps_settings(save):
    save.settings["music_volume"] = 0.1
    save.add_coins(50)
    save.reset_progress()
    assert save.coins == 0 and save.settings["music_volume"] == 0.1


def test_buy_ship_needs_coins(save):
    ok, _ = shop.buy_ship(save, "viper")
    assert not ok and not save.owns_ship("viper")
    save.add_coins(data.SHIPS["viper"].cost)
    ok, _ = shop.buy_ship(save, "viper")
    assert ok and save.owns_ship("viper") and save.coins == 0
    assert save.data["selected_ship"] == "viper"
    assert shop.buy_ship(save, "viper")[0] is False


def test_cannot_equip_unowned(save):
    assert shop.select_ship(save, "titan")[0] is False


def test_helper_buy_and_upgrade(save):
    assert shop.upgrade_helper(save, "missile")[0] is False  # none owned
    save.add_coins(10_000)
    assert shop.buy_helper(save, "missile")[0]
    for _ in range(data.HELPERS["missile"].max_level - 1):
        assert shop.upgrade_helper(save, "missile")[0]
    assert shop.upgrade_helper(save, "missile") == (False, "Already at max level.")
    assert save.helper_level("missile") == data.HELPERS["missile"].max_level


def test_helper_count_cap(save):
    save.add_coins(100_000)
    while shop.buy_helper(save, "gun")[0]:
        pass
    assert save.helper_count("gun") == data.HELPERS["gun"].max_count


def test_upgrades_capped(save):
    save.add_coins(100_000)
    for _ in range(20):
        shop.buy_upgrade(save, "clip")
    assert save.upgrade_level("clip") == data.UPGRADES["clip"].max_level


def test_loadout_respects_slots_and_mixes(save):
    save.add_coins(100_000)
    for k in data.HELPER_ORDER:
        while shop.buy_helper(save, k)[0]:
            pass
    lo = shop.loadout(save)
    assert len(lo) == data.SHIPS["starling"].helper_slots == 2
    assert {k for k, _ in lo} == {"gun", "missile"}  # mixed, not 2x gun


def test_boss_every_five_levels():
    for lvl in range(1, 41):
        assert levels.level_config(lvl).boss == (lvl % C.BOSS_EVERY == 0)
        assert data.is_boss_level(lvl) == (lvl % 5 == 0)


def test_levels_get_harder():
    a, b = levels.level_config(2), levels.level_config(14)
    assert b.cols >= a.cols and b.rows >= a.rows and b.speed > a.speed
    assert levels.boss_hp(20) > levels.boss_hp(5)


def test_boss_rotation():
    names = [data.boss_for_level(l)[0].key for l in (5, 10, 15, 20, 25)]
    assert names[:4] == ["warden", "queen", "devourer", "core"] and names[4] == "warden"


def test_every_boss_level_has_story_up_to_20():
    for lvl in (5, 10, 15, 20):
        assert story.chapter_after_boss(lvl) is not None


def test_pulse_cannon_keeps_original_three_ammo_rule():
    assert data.AMMO["pulse"].max_on_screen == 3


def test_every_buff_has_a_drop_weight():
    assert all(b.weight > 0 for b in data.BUFFS.values())


def test_todo_backlog_parser_finds_items():
    import importlib.util
    from pathlib import Path

    root = Path(__file__).resolve().parent.parent
    spec = importlib.util.spec_from_file_location("todo_to_issues", root / ".github" / "scripts" / "todo_to_issues.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    items = mod.parse_backlog((root / "docs" / "TODO.md").read_text(encoding="utf-8"))
    assert len(items) >= 10
    assert all(group != "general" for group, _ in items)  # every item sits under a ### group
    titles = [t for _, t in items]
    assert not any("Create a GitHub account" in t for t in titles)  # personal checklist is NOT turned into issues
