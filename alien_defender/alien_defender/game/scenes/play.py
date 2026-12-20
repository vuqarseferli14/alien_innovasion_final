"""The gameplay scene: waves, bosses, coins, buff bubbles, helpers, HUD."""
from __future__ import annotations

import math
import random
from collections.abc import Callable
from dataclasses import dataclass, field

import pygame

from .. import constants as C
from .. import shop
from ..data import BUFFS, SHIPS
from ..entities.boss import Boss
from ..entities.effects import FloatingTexts, ParticleSystem
from ..entities.enemies import Wave
from ..entities.helpers import Helper
from ..entities.pickups import Bubble, Coin, random_buff
from ..entities.player import Player
from ..graphics import Starfield, add_glow, coin_frames, heart_sprite, make_background
from ..levels import clear_bonus, level_config
from ..story import BOSS_TAUNTS, chapter_after_boss
from ..ui import Button, draw_text, panel
from .base import Scene

BANNER_TIME = 2.0
WARNING_TIME = 2.8


@dataclass
class InputFrame:
    move: pygame.Vector2 = field(default_factory=pygame.Vector2)
    fire: bool = False
    dash: bool = False


class PlayScene(Scene):
    def __init__(self, app, level: int | None = None) -> None:
        super().__init__(app)
        self.save = app.save
        self.level = level or self.save.level
        self.ship = SHIPS[self.save.data["selected_ship"]]
        self.player = Player(self.ship, self.save)
        self.stars = Starfield(seed=9, n=110)
        self.particles = ParticleSystem()
        self.texts = FloatingTexts()
        self.input_fn: Callable[[], InputFrame] | None = None  # tests inject input here
        self._dash_pressed = False

        self.score = 0
        self.run_coins = 0
        self.kills = 0
        self.time = 0.0
        self.shake = 0.0
        self.flash = 0.0
        self.white_flash = 0.0
        self.paused = False
        self.pause_buttons = [
            Button((C.WIDTH // 2 - 150, 330, 300, 54), "RESUME", self.toggle_pause, size=34),
            Button((C.WIDTH // 2 - 150, 400, 300, 54), "QUIT TO MENU", self.quit_to_menu, size=34, danger=True),
        ]
        self.pause_focus = 0
        self.over_buttons: list[Button] = []
        self.over_focus = 0
        self._sfx_cd: dict[str, float] = {}

        self.helpers: list[Helper] = []
        self._build_helpers()
        self.start_level(self.level)

    # ------------------------------------------------------------ setup
    def _build_helpers(self) -> None:
        lo = shop.loadout(self.save)
        self.helpers = [Helper(k, lvl, i, len(lo), self.player.pos) for i, (k, lvl) in enumerate(lo)]

    def start_level(self, level: int) -> None:
        self.level = level
        self.cfg = level_config(level)
        self.bullets: list = []
        self.enemy_bullets: list = []
        self.coins: list[Coin] = []
        self.bubbles: list[Bubble] = []
        self.minions: list = []
        self.wave: Wave | None = None
        self.boss: Boss | None = None
        self.banner_t = BANNER_TIME
        self.state_t = 0.0
        self.player.heal(1)
        d = self.save.data
        d["best_level"] = max(d["best_level"], level)
        d["level"] = level
        if self.cfg.boss:
            self.state = "warning"
            self.state_t = WARNING_TIME
            self.app.audio.sfx("warning")
            self.app.audio.play_music("boss")
        else:
            self.state = "play"
            self.wave = Wave(self.cfg)
            self.app.audio.play_music("game")

    # ------------------------------------------------------------ input
    def read_input(self) -> InputFrame:
        if self.input_fn is not None:
            return self.input_fn()
        keys = pygame.key.get_pressed()
        mv = pygame.Vector2(
            (keys[pygame.K_RIGHT] or keys[pygame.K_d]) - (keys[pygame.K_LEFT] or keys[pygame.K_a]),
            (keys[pygame.K_DOWN] or keys[pygame.K_s]) - (keys[pygame.K_UP] or keys[pygame.K_w]),
        )
        if mv.length_squared() > 1:
            mv.normalize_ip()
        fire = bool(keys[pygame.K_SPACE] or keys[pygame.K_z] or keys[pygame.K_j] or pygame.mouse.get_pressed()[0])
        dash = self._dash_pressed
        self._dash_pressed = False
        return InputFrame(mv, fire, dash)

    def handle_event(self, event: pygame.event.Event) -> None:
        st = self.state
        if event.type == pygame.KEYDOWN:
            k = event.key
            if st == "dead":
                self._over_key(k)
                return
            if self.paused:
                if k in (pygame.K_ESCAPE, pygame.K_p):
                    self.toggle_pause()
                elif k in (pygame.K_UP, pygame.K_DOWN, pygame.K_w, pygame.K_s):
                    self.pause_focus = 1 - self.pause_focus
                elif k in (pygame.K_RETURN, pygame.K_SPACE):
                    self.pause_buttons[self.pause_focus].click()
                return
            if k in (pygame.K_ESCAPE, pygame.K_p) and st in ("play", "warning"):
                self.toggle_pause()
            elif k in (pygame.K_LSHIFT, pygame.K_RSHIFT, pygame.K_k):
                self._dash_pressed = True
            elif k in (pygame.K_RETURN, pygame.K_SPACE) and st == "clear" and self.state_t > 0.8:
                self.next_level()
        elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            if st == "dead":
                for b in self.over_buttons:
                    if b.handle_event(event):
                        return
            elif self.paused:
                for b in self.pause_buttons:
                    if b.handle_event(event):
                        return
            elif st == "clear" and self.state_t > 0.8:
                self.next_level()
        elif event.type == pygame.WINDOWFOCUSLOST and self.state in ("play", "warning") and not self.paused:
            self.toggle_pause()

    def _over_key(self, k: int) -> None:
        if not self.over_buttons:
            return
        if k in (pygame.K_UP, pygame.K_w):
            self.over_focus = (self.over_focus - 1) % len(self.over_buttons)
        elif k in (pygame.K_DOWN, pygame.K_s):
            self.over_focus = (self.over_focus + 1) % len(self.over_buttons)
        elif k in (pygame.K_RETURN, pygame.K_SPACE):
            self.over_buttons[self.over_focus].click()

    # ------------------------------------------------------------ flow
    def toggle_pause(self) -> None:
        self.paused = not self.paused
        self.pause_focus = 0
        self.app.audio.sfx("click")

    def quit_to_menu(self) -> None:
        self.save.save()
        self.app.audio.sfx("back")
        from .menu import MenuScene
        self.app.change_scene(MenuScene(self.app))

    def retry(self) -> None:
        self.app.audio.sfx("click")
        self.app.change_scene(PlayScene(self.app, self.level))

    def to_hangar(self) -> None:
        self.app.audio.sfx("click")
        from .hangar import HangarScene
        self.app.change_scene(HangarScene(self.app))

    def next_level(self) -> None:
        """Called from the level-clear screen."""
        nxt = self.level + 1
        chapter = chapter_after_boss(self.level)
        self.save.save()
        if chapter is not None:
            from .story_scene import StoryScene
            self.save.mark_story_seen(chapter.key)
            self.save.save()
            self.app.change_scene(StoryScene(self.app, chapter.pages,
                                             lambda: self.app.change_scene(PlayScene(self.app, nxt))))
        else:
            self.start_level(nxt)
            self._build_helpers_keep_positions()

    def _build_helpers_keep_positions(self) -> None:
        for h in self.helpers:
            h.recharge = 0.0

    def _finish_level(self) -> None:
        bonus = clear_bonus(self.level)
        self.save.add_coins(bonus)
        self.run_coins += bonus
        self.bonus = bonus
        self.save.data["level"] = self.level + 1
        self.save.data["best_level"] = max(self.save.data["best_level"], self.level + 1)
        self.save.data["best_score"] = max(self.save.data["best_score"], self.score)
        if self.cfg.boss:
            self.player.hp = self.player.max_hp
        self.save.save()
        self.state = "clear"
        self.state_t = 0.0
        self.app.audio.sfx("level_clear")

    def _on_dead(self) -> None:
        d = self.save.data
        d["best_score"] = max(d["best_score"], self.score)
        d["stats"]["runs"] += 1
        self.save.save()
        self.state = "dead"
        self.state_t = 0.0
        self.over_focus = 0
        x = C.WIDTH // 2 - 160
        self.over_buttons = [
            Button((x, 410, 320, 52), "RETRY LEVEL", self.retry, size=32),
            Button((x, 474, 320, 52), "HANGAR", self.to_hangar, size=32),
            Button((x, 538, 320, 52), "MAIN MENU", self.quit_to_menu, size=32),
        ]

    # ------------------------------------------------------------ helpers
    def sfx(self, name: str, gap: float = 0.0, volume: float = 1.0) -> None:
        if gap > 0:
            if self._sfx_cd.get(name, 0.0) > 0:
                return
            self._sfx_cd[name] = gap
        self.app.audio.sfx(name, volume)

    def add_shake(self, amount: float) -> None:
        self.shake = min(18.0, self.shake + amount)

    def _alive_aliens(self) -> list:
        out = list(self.wave.alive) if self.wave else []
        out.extend(m for m in self.minions if not m.dead)
        return out

    def _targets(self) -> list:
        t = [a for a in self._alive_aliens() if a.pos.y > -8]
        if self.boss is not None and not self.boss.dead:
            t.append(self.boss)
        return t

    # ------------------------------------------------------------ update
    def update(self, dt: float) -> None:
        self.stars.update(dt, 1.0 + (2.5 if self.state == "clear" else 0.0))
        if self.paused:
            mouse = pygame.mouse.get_pos()
            for i, b in enumerate(self.pause_buttons):
                b.focused = i == self.pause_focus
                b.update(dt, mouse)
            return
        self.time += dt
        self.state_t += dt if self.state in ("clear", "dying", "dead") else 0.0
        for k in list(self._sfx_cd):
            self._sfx_cd[k] -= dt
        self.shake = max(0.0, self.shake - dt * 30)
        self.flash = max(0.0, self.flash - dt)
        self.white_flash = max(0.0, self.white_flash - dt * 1.6)
        self.banner_t = max(0.0, self.banner_t - dt)
        self.particles.update(dt)
        self.texts.update(dt)

        st = self.state
        if st == "dead":
            mouse = pygame.mouse.get_pos()
            for i, b in enumerate(self.over_buttons):
                b.focused = i == self.over_focus
                b.update(dt, mouse)
            return
        if st == "dying":
            self._update_projectiles_only(dt)
            if self.state_t > 1.5:
                self._on_dead()
            return

        if st == "warning":
            self.state_t -= dt
            if self.state_t <= 0:
                self.boss = Boss(self.level)
                self.state = "play"
                self.texts.add((C.WIDTH / 2, 230), BOSS_TAUNTS.get(self.boss.type.key, ""), C.ICE, 36, 2.6)

        self._update_world(dt, combat=st in ("play", "warning"), vacuum=st in ("winding", "clear"))

        if st == "play":
            self._check_end()
        elif st == "winding":
            self.state_t -= dt
            if self.boss is not None and random.random() < dt * 9:
                p = self.boss.pos + pygame.Vector2(random.uniform(-60, 60), random.uniform(-50, 50))
                self.particles.burst(p, random.choice(((255, 255, 255), self.boss.type.accent, self.boss.type.color)), 16)
                self.sfx("explode", 0.12, 0.7)
                self.add_shake(3)
            if self.state_t <= 0:
                self._finish_level()

    def _update_projectiles_only(self, dt: float) -> None:
        for b in self.enemy_bullets:
            b.update(dt)
        self.enemy_bullets = [b for b in self.enemy_bullets if not b.dead]

    def _update_world(self, dt: float, combat: bool, vacuum: bool) -> None:
        p = self.player
        inp = self.read_input()
        p.update(dt, inp.move, False, inp.dash)
        if p.dash_started:
            self.sfx("dash")
        if combat and inp.fire:
            main_active = sum(1 for b in self.bullets if b.kind == "main" and not b.dead)
            shots = p.try_fire(main_active)
            if shots:
                self.bullets.extend(shots)
                self.sfx("shoot", 0.03, 0.8)

        enemies_present = bool(self._targets()) and combat
        for h in self.helpers:
            shots = h.update(dt, p.pos, enemies_present, p.has("drive"))
            if shots:
                self.bullets.extend(shots)
                self.sfx("helper", 0.06, 0.6)

        if self.wave is not None and combat:
            self.wave.update(dt, p.pos, self.enemy_bullets)
        if self.boss is not None and not self.boss.dead:
            self.boss.update(dt, p.pos)
            self.enemy_bullets.extend(self.boss.pending_bullets)
            self.boss.pending_bullets.clear()
            self.minions.extend(self.boss.pending_minions)
            self.boss.pending_minions.clear()
        for m in self.minions:
            m.update(dt, None, p.pos, self.cfg, [], False)
        self.minions = [m for m in self.minions if not m.dead]

        targets = self._targets()
        for b in self.bullets:
            b.update(dt, targets)
        for b in self.enemy_bullets:
            b.update(dt)

        if combat:
            self._collide_player_bullets()
            self._collide_enemy_things()
        self._update_pickups(dt, vacuum)

        self.bullets = [b for b in self.bullets if not b.dead]
        self.enemy_bullets = [b for b in self.enemy_bullets if not b.dead]
        self.coins = [c for c in self.coins if not c.dead]
        self.bubbles = [b for b in self.bubbles if not b.dead]

        if self.wave is not None and combat and self.wave.lowest_y() > C.HEIGHT - 110:
            # the invaders have landed
            p.hp = 0
            self._player_died()

    # ------------------------------------------------------------ collisions
    def _collide_player_bullets(self) -> None:
        targets = self._targets()
        for b in self.bullets:
            if b.dead:
                continue
            for t in targets:
                if t.dead or id(t) in b.hit:
                    continue
                rad = t.radius * (0.82 if isinstance(t, Boss) else 1.0) + b.radius
                if (t.pos - b.pos).length_squared() <= rad * rad:
                    self._damage(t, b.damage, b.pos)
                    b.hit.add(id(t))
                    if len(b.hit) > b.pierce:
                        b.dead = True
                        break

    def _damage(self, target, dmg: float, at) -> None:
        self.particles.burst(at, (190, 225, 255), 5, speed=(40, 140), life=(0.15, 0.35), size=(1.5, 3))
        if isinstance(target, Boss):
            killed = target.take_damage(dmg)
            self.sfx("hit", 0.05, 0.6)
            if killed:
                self._boss_down()
        else:
            killed = target.take_damage(dmg)
            self.sfx("hit", 0.05, 0.6)
            if killed:
                self._kill_alien(target)

    def _kill_alien(self, a, drop: bool = True) -> None:
        if a.dead:
            return
        a.dead = True
        self.kills += 1
        self.save.data["stats"]["kills"] += 1
        self.score += a.type.score
        self.particles.burst(a.pos, a.type.color, 22)
        self.particles.burst(a.pos, (255, 255, 255), 8, speed=(30, 120), size=(2, 3))
        self.sfx("explode", 0.04, 0.8)
        self.add_shake(2.5 if a.type.key == "tank" else 1.2)
        if drop:
            self.coins.append(Coin(a.pos.x, a.pos.y, a.type.coins))
            if random.random() < a.type.bubble_chance:
                self.bubbles.append(Bubble(a.pos.x, a.pos.y, random_buff()))

    def _boss_down(self) -> None:
        boss = self.boss
        assert boss is not None
        boss.dead = True
        self.save.data["stats"]["bosses"] += 1
        self.score += 500 * boss.tier
        self.enemy_bullets.clear()
        for m in self.minions:
            self._kill_alien(m, drop=False)
        self.minions.clear()
        total = 40 + 10 * boss.tier
        for _ in range(8):
            c = Coin(boss.pos.x, boss.pos.y, max(1, total // 8))
            c.vel = pygame.Vector2(random.uniform(-220, 220), random.uniform(-260, -40))
            self.coins.append(c)
        for _ in range(3):
            self.bubbles.append(Bubble(boss.pos.x + random.uniform(-90, 90), boss.pos.y + random.uniform(-20, 40), random_buff()))
        self.particles.burst(boss.pos, boss.type.color, 90, speed=(80, 480), life=(0.6, 1.6), size=(3, 6))
        self.particles.burst(boss.pos, (255, 255, 255), 50, speed=(60, 360), life=(0.5, 1.2), size=(2, 5))
        self.sfx("big_explode")
        self.add_shake(16)
        self.white_flash = 0.8
        self.state = "winding"
        self.state_t = 2.3

    def _collide_enemy_things(self) -> None:
        p = self.player
        # guard drones shoot down bullets
        for h in self.helpers:
            b = h.try_block(self.enemy_bullets)
            if b is not None:
                b.dead = True
                self.particles.burst(b.pos, (110, 255, 190), 10, size=(1.5, 3))
                self.sfx("block", 0.05)

        for eb in self.enemy_bullets:
            if eb.dead:
                continue
            r = eb.radius + p.radius
            if (eb.pos - p.pos).length_squared() <= r * r:
                res = p.take_hit()
                if res != "ignored":
                    eb.dead = True
                    self._on_player_hit(res)
                    if not p.alive:
                        return

        for a in self._alive_aliens():
            r = a.radius * 0.85 + p.radius
            if a.pos.y > 0 and (a.pos - p.pos).length_squared() <= r * r:
                res = p.take_hit()
                if res != "ignored":
                    if a.take_damage(2):
                        self._kill_alien(a)
                    self._on_player_hit(res)
                    if not p.alive:
                        return

        boss = self.boss
        if boss is not None and not boss.dead and not boss.invulnerable:
            r = boss.radius * 0.7 + p.radius
            if (boss.pos - p.pos).length_squared() <= r * r:
                res = p.take_hit()
                if res != "ignored":
                    self._on_player_hit(res)

    def _on_player_hit(self, res: str) -> None:
        p = self.player
        if res == "shield":
            self.sfx("block")
            self.particles.burst(p.pos, (120, 220, 255), 14)
        elif res == "hurt":
            self.sfx("player_hit")
            self.add_shake(12)
            self.flash = 0.35
            self.particles.burst(p.pos, (255, 120, 140), 22)
        elif res == "dead":
            self._player_died()

    def _player_died(self) -> None:
        if self.state in ("dying", "dead"):
            return
        p = self.player
        p.alive = False
        self.particles.burst(p.pos, C.CYAN, 50, speed=(80, 380), life=(0.5, 1.3), size=(3, 5))
        self.particles.burst(p.pos, C.WHITE, 24, speed=(60, 240), size=(2, 4))
        self.sfx("big_explode", 0, 0.8)
        self.add_shake(16)
        self.flash = 0.5
        self.app.audio.stop_music(900)
        self.app.audio.sfx("game_over")
        self.state = "dying"
        self.state_t = 0.0

    # ------------------------------------------------------------ pickups
    def _update_pickups(self, dt: float, vacuum: bool) -> None:
        p = self.player
        magnet = 3000.0 if vacuum else p.current_magnet
        for c in self.coins:
            c.update(dt, p.pos, magnet)
            r = Coin.radius + p.radius + 8
            if not c.dead and (c.pos - p.pos).length_squared() <= r * r:
                c.dead = True
                self.save.add_coins(c.value)
                self.run_coins += c.value
                self.score += c.value
                self.sfx("coin", 0.04, 0.7)
                if c.value > 1:
                    self.texts.add(p.pos + pygame.Vector2(0, -30), f"+{c.value}", C.GOLD, 24, 0.8)
        for b in self.bubbles:
            b.update(dt)
            r = Bubble.radius + p.radius + 6
            if not b.dead and (b.pos - p.pos).length_squared() <= r * r:
                b.dead = True
                self._apply_buff(b.kind, b.pos)

    def _apply_buff(self, kind: str, pos) -> None:
        buff = BUFFS[kind]
        p = self.player
        self.sfx("powerup")
        self.particles.burst(pos, buff.color, 20)
        self.texts.add((pos.x, pos.y - 20), buff.name, buff.color, 28, 1.3)
        if kind == "repair":
            p.heal(1)
        elif kind == "nova":
            self._nova()
        else:
            p.add_buff(kind, buff.duration)

    def _nova(self) -> None:
        self.white_flash = 0.9
        self.sfx("nova")
        self.add_shake(10)
        for a in self._alive_aliens():
            self._kill_alien(a)
        self.enemy_bullets.clear()
        if self.boss is not None and not self.boss.dead:
            if self.boss.take_damage(self.boss.max_hp * 0.07):
                self._boss_down()

    # ------------------------------------------------------------ level end
    def _check_end(self) -> None:
        if self.boss is not None:
            return  # _boss_down handles it
        if self.wave is not None and not self.wave.alive and not any(not m.dead for m in self.minions):
            self.enemy_bullets.clear()
            self.state = "winding"
            self.state_t = 0.8

    # ------------------------------------------------------------ draw
    def draw(self, surf: pygame.Surface) -> None:
        canvas = pygame.Surface((C.WIDTH, C.HEIGHT))
        self._draw_world(canvas)
        self._draw_hud(canvas)
        ox = oy = 0
        if self.shake > 0 and self.save.settings.get("shake", True):
            ox = int(random.uniform(-self.shake, self.shake))
            oy = int(random.uniform(-self.shake, self.shake))
        surf.fill(C.BLACK)
        surf.blit(canvas, (ox, oy))
        if self.paused:
            self._draw_pause(surf)
        if self.state == "dead":
            self._draw_game_over(surf)
        elif self.state == "clear":
            self._draw_clear(surf)

    def _draw_world(self, s: pygame.Surface) -> None:
        s.blit(make_background(), (0, 0))
        self.stars.draw(s)
        for c in self.coins:
            c.draw(s)
        for b in self.bubbles:
            b.draw(s)
        if self.wave is not None:
            for a in self.wave.alive:
                a.draw(s)
        for m in self.minions:
            m.draw(s)
        if self.boss is not None and not self.boss.dead:
            self.boss.draw(s)
        for h in self.helpers:
            if self.player.alive:
                h.draw(s)
        self.player.draw(s)
        for b in self.bullets:
            b.draw(s)
        for b in self.enemy_bullets:
            b.draw(s)
        self.particles.draw(s)
        self.texts.draw(s)
        if self.white_flash > 0:
            v = pygame.Surface((C.WIDTH, C.HEIGHT))
            v.fill(C.WHITE)
            v.set_alpha(int(200 * min(1.0, self.white_flash)))
            s.blit(v, (0, 0))
        if self.flash > 0:
            v = pygame.Surface((C.WIDTH, C.HEIGHT), pygame.SRCALPHA)
            v.fill((255, 40, 70, int(90 * min(1.0, self.flash / 0.35))))
            s.blit(v, (0, 0))

    def _draw_hud(self, s: pygame.Surface) -> None:
        p = self.player
        # hearts
        full = heart_sprite(24, True)
        empty = heart_sprite(24, False)
        for i in range(min(p.max_hp, 14)):
            s.blit(full if i < p.hp else empty, (14 + i * 27, 12))
        # ammo pips
        active = sum(1 for b in self.bullets if b.kind == "main" and not b.dead)
        left = max(0, p.max_bullets - active)
        for i in range(p.max_bullets):
            r = pygame.Rect(16 + i * 14, 46, 9, 18)
            pygame.draw.rect(s, p.ammo.color if i < left else (18, 30, 66), r, border_radius=3)
            pygame.draw.rect(s, (50, 110, 230), r, 1, border_radius=3)
        # dash meter
        ready = 1 - p.dash_cd / C.DASH_COOLDOWN
        pygame.draw.rect(s, (14, 24, 56), (16, 72, 90, 7), border_radius=3)
        pygame.draw.rect(s, C.CYAN if ready >= 1 else (40, 90, 200), (16, 72, int(90 * ready), 7), border_radius=3)
        draw_text(s, "DASH", 16, (110, 150, 220), (112, 76), "midleft", shadow=None)

        # level + score + coins
        draw_text(s, f"LEVEL {self.level}", 34, C.ICE, (C.WIDTH // 2, 22) if self.boss is None else (C.WIDTH // 2, 62))
        draw_text(s, f"{self.score:,}", 34, C.ICE, (C.WIDTH - 16, 22), "midright")
        coin = coin_frames(10)[0]
        rect = draw_text(s, f"{self.save.coins}", 30, C.GOLD, (C.WIDTH - 16, 52), "midright")
        s.blit(coin, coin.get_rect(midright=(rect.left - 6, rect.centery)))
        if self.run_coins:
            draw_text(s, f"+{self.run_coins} this run", 18, (150, 130, 60), (C.WIDTH - 16, 74), "midright", shadow=None)

        # boss bar
        b = self.boss
        if b is not None and not b.dead:
            w = 520
            x = C.WIDTH // 2 - w // 2
            draw_text(s, f"{b.type.name}  -  {b.type.title}", 24, b.type.accent, (C.WIDTH // 2, 18))
            pygame.draw.rect(s, (14, 22, 50), (x, 32, w, 16), border_radius=6)
            frac = max(0.0, b.hp / b.max_hp)
            pygame.draw.rect(s, b.type.color, (x, 32, int(w * frac), 16), border_radius=6)
            pygame.draw.rect(s, b.type.accent, (x, 32, int(w * frac), 6), border_radius=6)
            for t in (0.33, 0.66):
                pygame.draw.line(s, (6, 10, 30), (x + w * t, 32), (x + w * t, 48), 2)
            pygame.draw.rect(s, (60, 110, 230), (x, 32, w, 16), 2, border_radius=6)

        # active buffs
        for i, (key, left_t) in enumerate(sorted(p.buffs.items())):
            buff = BUFFS[key]
            y = C.HEIGHT - 28 - i * 26
            pygame.draw.rect(s, (8, 14, 36), (14, y - 10, 170, 20), border_radius=6)
            frac = min(1.0, left_t / buff.duration)
            pygame.draw.rect(s, buff.color, (14, y - 10, int(170 * frac), 20), border_radius=6)
            pygame.draw.rect(s, (60, 110, 230), (14, y - 10, 170, 20), 1, border_radius=6)
            draw_text(s, f"{buff.name}  {left_t:0.0f}s", 18, C.WHITE, (20, y), "midleft")

        # banners
        if self.state == "warning":
            on = int(self.time * 5) % 2 == 0
            col = C.RED if on else C.BLUE
            draw_text(s, "WARNING", 110, col, (C.WIDTH // 2, 250))
            from ..data import boss_for_level
            bt, _ = boss_for_level(self.level)
            draw_text(s, f"{bt.name} APPROACHES", 40, C.ICE, (C.WIDTH // 2, 320))
        elif self.banner_t > 0 and self.state == "play":
            a = int(255 * min(1.0, self.banner_t / 0.6, (BANNER_TIME - self.banner_t) / 0.3 + 0.01))
            draw_text(s, f"LEVEL {self.level}", 100, C.CYAN, (C.WIDTH // 2, 300), alpha=max(0, min(255, a)))
            draw_text(s, "Defend Earth!" if self.level == 1 else "Get ready!", 34, C.ICE, (C.WIDTH // 2, 360),
                      alpha=max(0, min(255, a)))
        if self.level == 1 and self.time < 7 and self.state == "play":
            draw_text(s, "WASD / Arrows move   -   SPACE shoot   -   SHIFT dash   -   P pause", 24, (120, 160, 230),
                      (C.WIDTH // 2, C.HEIGHT - 20))

    def _overlay(self, surf: pygame.Surface, alpha: int = 150) -> None:
        v = pygame.Surface((C.WIDTH, C.HEIGHT))
        v.fill((0, 2, 10))
        v.set_alpha(alpha)
        surf.blit(v, (0, 0))

    def _draw_pause(self, surf: pygame.Surface) -> None:
        self._overlay(surf, 170)
        draw_text(surf, "PAUSED", 90, C.CYAN, (C.WIDTH // 2, 240))
        for b in self.pause_buttons:
            b.draw(surf)

    def _draw_game_over(self, surf: pygame.Surface) -> None:
        self._overlay(surf, 190)
        draw_text(surf, "GAME OVER", 100, C.RED, (C.WIDTH // 2, 150))
        draw_text(surf, f"Reached level {self.level}", 36, C.ICE, (C.WIDTH // 2, 232))
        rows = [("Score", f"{self.score:,}"), ("Aliens downed", str(self.kills)), ("Coins this run", str(self.run_coins))]
        for i, (k, v) in enumerate(rows):
            draw_text(surf, f"{k}:  {v}", 32, C.CYAN if i != 2 else C.GOLD, (C.WIDTH // 2, 290 + i * 36))
        for b in self.over_buttons:
            b.draw(surf)

    def _draw_clear(self, surf: pygame.Surface) -> None:
        rect = pygame.Rect(C.WIDTH // 2 - 280, 200, 560, 260)
        panel(surf, rect, (6, 14, 40), C.CYAN, 3, 16, alpha=225)
        title = "BOSS DEFEATED!" if self.cfg.boss else "LEVEL CLEARED"
        draw_text(surf, title, 62, C.CYAN, (rect.centerx, rect.y + 56))
        draw_text(surf, f"Level {self.level}  -  Score {self.score:,}", 30, C.ICE, (rect.centerx, rect.y + 112))
        coin = coin_frames(12)[int(self.time * 10) % 8]
        r = draw_text(surf, f"Clear bonus  +{getattr(self, 'bonus', 0)}", 36, C.GOLD, (rect.centerx + 14, rect.y + 160))
        surf.blit(coin, coin.get_rect(midright=(r.left - 8, r.centery)))
        nxt = self.level + 1
        from ..data import is_boss_level
        label = f"Next: LEVEL {nxt}" + ("  -  BOSS!" if is_boss_level(nxt) else "")
        draw_text(surf, label, 28, (150, 190, 255), (rect.centerx, rect.y + 204))
        if self.state_t > 0.8 and int(self.time * 2) % 2 == 0:
            draw_text(surf, "Press SPACE or click to continue", 24, (110, 150, 220), (rect.centerx, rect.bottom - 22))


def _unused() -> None:  # keep linters quiet about helper imports used only in some branches
    _ = (math, add_glow)
