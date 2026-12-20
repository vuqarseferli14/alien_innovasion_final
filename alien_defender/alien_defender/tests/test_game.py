"""Headless gameplay tests: scenes build, run, and a bot can beat the boss levels."""
import random

import pygame

from game import constants as C
from game import data
from game.entities.player import Player
from game.scenes.play import InputFrame, PlayScene


def run(app, scene, frames, dt=1 / 60):
    app.scene = scene
    for _ in range(frames):
        app.frame(dt, [])


def test_all_menu_scenes_draw(app):
    from game.scenes.hangar import HangarScene
    from game.scenes.menu import MenuScene
    from game.scenes.settings import SettingsScene
    from game.scenes.story_scene import ChapterSelectScene
    for cls in (MenuScene, SettingsScene, ChapterSelectScene, HangarScene):
        run(app, cls(app), 5)
    for tab in range(3):
        run(app, HangarScene(app, tab), 3)


def test_hangar_purchase_flow(app):
    from game.scenes.hangar import HangarScene
    app.save.reset_progress()
    app.save.add_coins(5000)
    sc = HangarScene(app, 1)
    sc._do(__import__("game.shop", fromlist=["x"]).buy_helper, "gun")
    assert app.save.helper_count("gun") == 2
    app.save.reset_progress()


def test_player_moves_in_all_directions_and_is_clamped(app):
    from game.save import SaveData
    sd = SaveData()
    p = Player(data.SHIPS["starling"], sd)
    start = p.pos.copy()
    for _ in range(30):
        p.update(1 / 60, pygame.Vector2(0, -1), False, False)
    assert p.pos.y < start.y  # forward
    for _ in range(300):
        p.update(1 / 60, pygame.Vector2(0, -1), False, False)
    assert p.pos.y >= C.PLAYER_TOP  # clamped
    for _ in range(300):
        p.update(1 / 60, pygame.Vector2(1, 1), False, False)
    assert p.pos.x <= C.WIDTH - 28 and p.pos.y <= C.PLAYER_BOTTOM


def test_dash_is_fast_and_grants_invulnerability(app):
    from game.save import SaveData
    p = Player(data.SHIPS["starling"], SaveData())
    p.update(1 / 60, pygame.Vector2(1, 0), False, True)
    assert p.dash_t > 0 and p.take_hit() == "ignored"


def test_ammo_limit_three(app):
    from game.save import SaveData
    p = Player(data.SHIPS["starling"], SaveData())
    active = []
    for _ in range(100):
        p.update(1 / 60, pygame.Vector2(), False, False)
        shots = p.try_fire(len(active))
        active.extend(shots)
    assert len(active) == 3


def test_buffs_expand_ammo_and_triple_shot(app):
    from game.save import SaveData
    p = Player(data.SHIPS["starling"], SaveData())
    base = p.max_bullets
    p.add_buff("ammo", 5)
    p.add_buff("triple", 5)
    assert p.max_bullets == base + 6
    assert len(p._angles()) == 3


def test_shield_blocks_damage(app):
    from game.save import SaveData
    p = Player(data.SHIPS["starling"], SaveData())
    p.add_buff("shield", 5)
    hp = p.hp
    assert p.take_hit() == "shield" and p.hp == hp


def test_all_ships_fire_their_ammo(app):
    from game.save import SaveData
    for key, ship in data.SHIPS.items():
        p = Player(ship, SaveData())
        shots = p.try_fire(0)
        assert shots, key
        if ship.ammo == "spread":
            assert len(shots) == 3
        if ship.ammo == "homing":
            assert shots[0].homing > 0


def bot_input(scene):
    """Very simple autopilot: line up under the nearest alien/boss and hold fire."""
    def fn():
        p = scene.player
        targets = scene._targets()
        mv = pygame.Vector2()
        if targets:
            t = min(targets, key=lambda e: abs(e.pos.x - p.pos.x))
            dx = t.pos.x - p.pos.x
            mv.x = max(-1, min(1, dx / 30))
        if p.hp < 100:  # mortal bot: dodge the closest incoming bullet
            for b in scene.enemy_bullets:
                if 0 < p.pos.y - b.pos.y < 160 and abs(b.pos.x - p.pos.x) < 40:
                    mv.x = -1 if b.pos.x >= p.pos.x else 1
                    break
        mv.y = 0.3 if p.pos.y < C.HEIGHT - 120 else -0.2
        return InputFrame(mv, True, False)
    return fn


def god(scene):
    """Test-only: make the player unkillable and strong so the run finishes quickly."""
    p = scene.player
    p.hp = p.max_hp = 999
    orig = p.update

    def boosted(dt, move, firing, dash):
        for k in ("rapid", "power", "ammo"):
            p.add_buff(k, 5)
        orig(dt, move, firing, dash)

    p.update = boosted


def play_until_clear(app, sc, max_seconds=240):
    """Drive a god-mode bot until the level-clear screen shows. Returns the scene."""
    app.scene = sc
    sc.input_fn = bot_input(sc)
    god(sc)
    for _ in range(int(60 * max_seconds)):
        app.frame(1 / 60, [])
        if sc.state == "clear" and sc.state_t > 0.9:
            return sc
    raise AssertionError(f"level {sc.level} not cleared (state={sc.state})")


def test_bot_clears_levels_and_first_boss(app):
    """Levels 1-5 (boss on 5) with a god-mode bot: no crash, coins and stats progress."""
    random.seed(4)
    app.save.reset_progress()
    sc = PlayScene(app, 1)
    for lvl in range(1, 6):
        sc = play_until_clear(app, sc)
        assert sc.level == lvl
        if lvl < 5:
            sc.next_level()
            assert sc.level == lvl + 1 and sc.state in ("play", "warning")
    assert sc.cfg.boss and sc.boss is not None and sc.boss.dead
    assert app.save.coins > 0
    assert app.save.data["stats"]["bosses"] == 1
    assert app.save.level == 6 and app.save.data["best_level"] == 6
    app.save.reset_progress()


def test_queen_boss_level_ten(app):
    random.seed(2)
    app.save.reset_progress()
    sc = play_until_clear(app, PlayScene(app, 10))
    assert sc.boss.type.key == "queen" and sc.boss.dead
    assert app.save.level == 11
    app.save.reset_progress()


def test_story_plays_after_boss_then_next_level(app):
    from game.scenes.story_scene import StoryScene
    app.save.reset_progress()
    sc = play_until_clear(app, PlayScene(app, 5))
    sc.next_level()
    for _ in range(30):  # fade out into the story scene
        app.frame(1 / 60, [])
    assert isinstance(app.scene, StoryScene)
    story_scene = app.scene
    for _ in range(40):  # skip every page
        story_scene.advance()
        story_scene.advance()
        app.frame(1 / 60, [])
        if not isinstance(app.scene, StoryScene):
            break
    for _ in range(30):
        app.frame(1 / 60, [])
    assert isinstance(app.scene, PlayScene) and app.scene.level == 6
    app.save.reset_progress()


def test_every_boss_type_spawns_and_attacks(app):
    from game.entities.boss import Boss
    for lvl in (5, 10, 15, 20):
        b = Boss(lvl)
        shots = 0
        for i in range(60 * 14):
            b.update(1 / 60, pygame.Vector2(480, 600))
            shots += len(b.pending_bullets) + len(b.pending_minions)
            b.pending_bullets.clear()
            b.pending_minions.clear()
            if i == 60 * 6:
                b.hp = b.max_hp * 0.5
            if i == 60 * 10:
                b.hp = b.max_hp * 0.2
        assert shots > 5, lvl
        assert b.phase == 3


def test_player_death_flow(app):
    app.save.reset_progress()
    sc = PlayScene(app, 1)
    app.scene = sc
    sc.input_fn = lambda: InputFrame(pygame.Vector2(), False, False)
    sc.player.hp = 1
    from game.entities.projectiles import EnemyBullet
    sc.enemy_bullets.append(EnemyBullet(sc.player.pos.x, sc.player.pos.y, 0, 0))
    for _ in range(200):
        app.frame(1 / 60, [])
    assert sc.state == "dead" and sc.over_buttons
    app.save.reset_progress()


def test_pause_and_buff_pickup(app):
    sc = PlayScene(app, 1)
    app.scene = sc
    sc.toggle_pause()
    t = sc.time
    for _ in range(10):
        app.frame(1 / 60, [])
    assert sc.time == t  # frozen
    sc.toggle_pause()
    from game.entities.pickups import Bubble
    sc.bubbles.append(Bubble(sc.player.pos.x, sc.player.pos.y, "rapid"))
    sc.input_fn = lambda: InputFrame()
    for _ in range(5):
        app.frame(1 / 60, [])
    assert sc.player.has("rapid")


def test_audio_synth_and_settings_volume(app):
    from game import synth
    for name in synth.TRACKS:
        arr = synth.make_track(name)
        assert arr.ndim == 2 and arr.shape[1] == 2 and arr.shape[0] > synth.SR * 5
    app.save.settings["mute"] = True
    assert app.audio._music_volume() == 0.0 and app.audio._sfx_volume() == 0.0
    app.save.settings["mute"] = False
