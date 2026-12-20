"""Aliens and the formation (wave) they fly in."""
from __future__ import annotations

import itertools
import math
import random

import pygame

from .. import constants as C
from ..data import ALIENS, AlienType
from ..graphics import alien_frames
from ..levels import LevelConfig
from .projectiles import EnemyBullet

_ids = itertools.count(1)

SPACING_X = 64
SPACING_Y = 54
ENTRY_TIME = 1.7


class Alien:
    def __init__(self, atype: AlienType, hp: float, pos, col: int = 0, row: int = 0) -> None:
        self.type = atype
        self.hp = self.max_hp = float(hp)
        self.pos = pygame.Vector2(pos)
        self.radius = atype.radius
        self.col, self.row = col, row
        self.id = next(_ids)
        self.state = "formation"  # formation | dive | return
        self.fire_timer = random.uniform(1.5, 5.0)
        self.anim = random.uniform(0, 10)
        self.flash = 0.0
        self.dead = False
        self.escaped = False
        self.dive_t = 0.0
        self.dive_x0 = 0.0
        self.dive_drift = 0.0
        self.dive_speed = 250.0

    # --------------------------------------------------------------- combat
    def take_damage(self, dmg: float) -> bool:
        self.hp -= dmg
        self.flash = 0.08
        return self.hp <= 0

    def start_dive(self, target_x: float, target_y: float, speed: float) -> None:
        self.state = "dive"
        self.dive_t = 0.0
        self.dive_x0 = self.pos.x
        self.dive_speed = speed
        travel = max(0.6, (target_y - self.pos.y) / speed)
        self.dive_drift = (target_x - self.pos.x) / travel * 0.85

    # --------------------------------------------------------------- update
    def update(self, dt: float, wave: "Wave | None", player_pos, cfg: LevelConfig, bullets_out: list,
               can_shoot: bool) -> None:
        self.anim += dt
        self.flash = max(0.0, self.flash - dt)

        if self.state == "formation" and wave is not None:
            slot = wave.slot_pos(self)
            self.pos.update(slot.x, slot.y + math.sin(self.anim * 2.2 + self.col) * 3)
        elif self.state == "dive":
            self.dive_t += dt
            self.pos.y += self.dive_speed * dt
            self.pos.x = self.dive_x0 + self.dive_drift * self.dive_t + math.sin(self.dive_t * 3.2) * 42
            if self.pos.y > C.HEIGHT + 40:
                if wave is None:
                    self.dead = self.escaped = True
                else:
                    self.state = "return"
                    self.pos.y = -40
        elif self.state == "return" and wave is not None:
            slot = wave.slot_pos(self)
            to = slot - self.pos
            if to.length() < 8:
                self.state = "formation"
            else:
                self.pos += to.normalize() * 280 * dt

        # shooting (only from formation, only when visible)
        if self.type.fire > 0 and self.state == "formation" and self.pos.y > 10:
            self.fire_timer -= dt
            if self.fire_timer <= 0:
                self.fire_timer = random.uniform(2.4, 5.2) / (1 + 0.05 * cfg.level) / self.type.fire
                if can_shoot and wave is not None and wave.can_fire():
                    self._shoot(player_pos, cfg, bullets_out)

    def _shoot(self, player_pos, cfg: LevelConfig, out: list) -> None:
        origin = (self.pos.x, self.pos.y + self.radius)
        speed = cfg.bullet_speed
        if self.type.key == "tank":
            base = math.atan2(player_pos[1] - origin[1], player_pos[0] - origin[0])
            for off in (-0.28, 0.0, 0.28):
                out.append(EnemyBullet.angled(origin, base + off, speed * 0.9))
        else:
            out.append(EnemyBullet.aimed(origin, player_pos, speed, jitter=random.uniform(-0.12, 0.12)))

    # --------------------------------------------------------------- draw
    def draw(self, surf: pygame.Surface) -> None:
        frames = alien_frames(self.type.key, self.radius)
        img = frames[int(self.anim * 4) % 2]
        if self.flash > 0:
            img = img.copy()
            img.fill((120, 120, 120, 0), special_flags=pygame.BLEND_RGB_ADD)
        surf.blit(img, img.get_rect(center=self.pos))
        if self.type.key == "tank" and self.hp < self.max_hp:
            w = 34
            pygame.draw.rect(surf, (20, 30, 60), (self.pos.x - w / 2, self.pos.y - self.radius - 10, w, 4))
            pygame.draw.rect(surf, C.GREEN, (self.pos.x - w / 2, self.pos.y - self.radius - 10,
                                            w * max(0.0, self.hp / self.max_hp), 4))


class Wave:
    """A grid of aliens that marches sideways and steps down."""

    def __init__(self, cfg: LevelConfig) -> None:
        self.cfg = cfg
        self.aliens: list[Alien] = []
        self.cols = cfg.cols
        self.rows = cfg.rows
        self.shift_x = 0.0
        self.base_y = 84.0
        self.dir = 1
        self.total = cfg.rows * cfg.cols
        self.entry = 0.0
        self.dive_timer = random.uniform(2.0, 4.0)
        for r in range(cfg.rows):
            atype = ALIENS[cfg.row_types[r]]
            hp = atype.hp + (cfg.hp_bonus if atype.key != "drone" else cfg.hp_bonus // 2)
            for c in range(cfg.cols):
                a = Alien(atype, hp, (0, 0), c, r)
                a.pos.update(self.slot_pos(a))
                self.aliens.append(a)

    def slot_pos(self, a: Alien) -> pygame.Vector2:
        x = C.WIDTH / 2 + (a.col - (self.cols - 1) / 2) * SPACING_X + self.shift_x
        y = self.base_y + a.row * SPACING_Y - self._entry_offset()
        return pygame.Vector2(x, y)

    def _entry_offset(self) -> float:
        t = min(1.0, self.entry / ENTRY_TIME)
        return (1 - (1 - (1 - t) ** 3)) * 320  # ease-out drop-in from above

    def can_fire(self) -> bool:
        return self.entry >= ENTRY_TIME

    @property
    def alive(self) -> list[Alien]:
        return [a for a in self.aliens if not a.dead]

    def update(self, dt: float, player_pos, bullets: list) -> None:
        self.entry += dt
        alive = self.alive
        if not alive:
            return
        frac_dead = 1 - len(alive) / self.total
        speed = self.cfg.speed * (1 + 1.2 * frac_dead)
        if self.entry >= ENTRY_TIME:
            self.shift_x += self.dir * speed * dt
            min_c = min(a.col for a in alive)
            max_c = max(a.col for a in alive)
            left = C.WIDTH / 2 + (min_c - (self.cols - 1) / 2) * SPACING_X + self.shift_x - 26
            right = C.WIDTH / 2 + (max_c - (self.cols - 1) / 2) * SPACING_X + self.shift_x + 26
            if self.dir > 0 and right > C.WIDTH - 16:
                self.dir = -1
                self.base_y += 18
            elif self.dir < 0 and left < 16:
                self.dir = 1
                self.base_y += 18

            # dive attacks
            if self.cfg.dive_interval > 0:
                self.dive_timer -= dt
                if self.dive_timer <= 0:
                    self.dive_timer = self.cfg.dive_interval * random.uniform(0.8, 1.25)
                    candidates = [a for a in alive if a.state == "formation"]
                    if candidates:
                        a = random.choice(candidates)
                        a.start_dive(player_pos[0], player_pos[1], 230 + 8 * self.cfg.level)

        can_shoot = len(bullets) < self.cfg.max_enemy_bullets
        for a in alive:
            a.update(dt, self, player_pos, self.cfg, bullets, can_shoot)

    def lowest_y(self) -> float:
        ys = [a.pos.y for a in self.alive if a.state == "formation"]
        return max(ys) if ys else 0.0

    def push_back(self, amount: float) -> None:
        self.base_y = max(60.0, self.base_y - amount)
