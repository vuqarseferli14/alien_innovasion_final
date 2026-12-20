"""Boss fights. Every 5th level ends with one of four bosses, each with 3 phases."""
from __future__ import annotations

import math
import random

import pygame

from .. import constants as C
from ..data import ALIENS, boss_for_level
from ..graphics import add_glow, boss_sprite
from ..levels import boss_hp, level_config
from .enemies import Alien
from .projectiles import EnemyBullet

HOME_Y = 135


class Boss:
    def __init__(self, level: int) -> None:
        self.level = level
        self.type, self.tier = boss_for_level(level)
        self.max_hp = boss_hp(level)
        self.hp = self.max_hp
        self.radius = self.type.radius
        self.pos = pygame.Vector2(C.WIDTH / 2, -150)
        self.state = "enter"  # enter | fight
        self.t = 0.0
        self.dead = False
        self.flash = 0.0
        self.speed = level_config(level).bullet_speed
        self.pending_bullets: list[EnemyBullet] = []
        self.pending_minions: list[Alien] = []
        self.attack_cd = 1.6
        self.minion_cd = 3.5
        self.charge_cd = 4.5
        self.charge_state: str | None = None
        self.charge_t = 0.0
        self.attack_n = 0
        self.spiral = 0.0
        self.landed = False  # set for one frame when a charge hits the bottom

    # ------------------------------------------------------------ state
    @property
    def phase(self) -> int:
        r = self.hp / self.max_hp
        return 1 if r > 0.66 else 2 if r > 0.33 else 3

    @property
    def invulnerable(self) -> bool:
        return self.state == "enter"

    @property
    def charging(self) -> bool:
        return self.charge_state == "dash"

    def take_damage(self, dmg: float) -> bool:
        if self.invulnerable or self.dead:
            return False
        self.hp -= dmg
        self.flash = 0.07
        return self.hp <= 0

    # ------------------------------------------------------------ bullets
    def _origin(self) -> tuple[float, float]:
        return (self.pos.x, self.pos.y + self.radius * 0.6)

    def _aim_fan(self, player_pos, n: int, spread_deg: float, speed: float = 1.0) -> None:
        o = self._origin()
        base = math.atan2(player_pos[1] - o[1], player_pos[0] - o[0])
        for i in range(n):
            off = 0.0 if n == 1 else (i / (n - 1) - 0.5) * math.radians(spread_deg)
            self.pending_bullets.append(EnemyBullet.angled(o, base + off, self.speed * speed))

    def _fan_down(self, n: int, spread_deg: float, speed: float = 0.9) -> None:
        o = self._origin()
        for i in range(n):
            off = (i / (n - 1) - 0.5) * math.radians(spread_deg)
            self.pending_bullets.append(EnemyBullet.angled(o, math.pi / 2 + off, self.speed * speed))

    def _radial(self, n: int, offset: float = 0.0, speed: float = 0.8) -> None:
        o = self._origin()
        for i in range(n):
            self.pending_bullets.append(
                EnemyBullet.angled(o, offset + math.tau * i / n, self.speed * speed, radius=6))

    def _spawn_minions(self, n: int, player_pos) -> None:
        for i in range(n):
            m = Alien(ALIENS["minion"], 1, (self.pos.x + (i - (n - 1) / 2) * 50, self.pos.y + self.radius * 0.5))
            m.start_dive(player_pos[0] + random.uniform(-120, 120), player_pos[1], 190 + 6 * self.tier)
            self.pending_minions.append(m)

    # ------------------------------------------------------------ update
    def update(self, dt: float, player_pos) -> None:
        self.t += dt
        self.flash = max(0.0, self.flash - dt)
        self.landed = False
        if self.state == "enter":
            self.pos.y += (HOME_Y - self.pos.y) * min(1.0, dt * 1.8) + 30 * dt
            if self.pos.y >= HOME_Y - 3:
                self.pos.y = HOME_Y
                self.state = "fight"
            return
        self._move(dt, player_pos)
        getattr(self, "_attack_" + self.type.key)(dt, player_pos)

    def _move(self, dt: float, player_pos) -> None:
        key, phase, t = self.type.key, self.phase, self.t
        w = C.WIDTH
        if key == "warden":
            self.pos.x = w / 2 + math.sin(t * (0.55 + 0.15 * phase)) * w * 0.36
            self.pos.y = HOME_Y + math.sin(t * 1.3) * 10
        elif key == "queen":
            self.pos.x = w / 2 + math.sin(t * 0.45) * w * 0.3
            self.pos.y = HOME_Y + 8 + math.sin(t * 0.9) * 18
        elif key == "core":
            self.pos.x = w / 2 + math.sin(t * 0.6) * w * 0.28
            self.pos.y = HOME_Y + math.sin(t * 1.1) * 14
        else:  # devourer: drifts toward the player and charges
            self._move_devourer(dt, player_pos)

    def _move_devourer(self, dt: float, player_pos) -> None:
        phase = self.phase
        if self.charge_state is None:
            target_x = C.WIDTH / 2 * 0.4 + player_pos[0] * 0.6
            self.pos.x += max(-110 * dt, min(110 * dt, target_x - self.pos.x))
            self.pos.y = HOME_Y + math.sin(self.t * 1.2) * 12
            self.charge_cd -= dt
            if self.charge_cd <= 0:
                self.charge_state = "wind"
                self.charge_t = 0.75
                self._charge_x = player_pos[0]
        elif self.charge_state == "wind":
            self.charge_t -= dt
            self.pos.x += (self._charge_x - self.pos.x) * min(1.0, dt * 6)
            self.pos.x += math.sin(self.t * 70) * 1.8  # shudder: telegraph
            if self.charge_t <= 0:
                self.charge_state = "dash"
        elif self.charge_state == "dash":
            self.pos.y += 640 * dt
            if self.pos.y >= C.PLAYER_TOP + 70:
                self.charge_state = "back"
                self.landed = True
        else:  # back
            self.pos.y -= 280 * dt
            if self.pos.y <= HOME_Y:
                self.pos.y = HOME_Y
                self.charge_state = None
                self.charge_cd = 4.6 - 0.9 * phase

    def _attack_warden(self, dt: float, p) -> None:
        self.attack_cd -= dt
        if self.attack_cd > 0:
            return
        self.attack_n += 1
        phase = self.phase
        if phase == 1:
            self._aim_fan(p, 3, 24)
            self.attack_cd = 1.4
        elif phase == 2:
            if self.attack_n % 2:
                self._aim_fan(p, 3, 24)
            else:
                self._fan_down(7, 80)
            self.attack_cd = 1.15
        else:
            self._fan_down(9, 100)
            self._aim_fan(p, 1, 0, 1.15)
            self.attack_cd = 0.95

    def _attack_queen(self, dt: float, p) -> None:
        phase = self.phase
        self.minion_cd -= dt
        if self.minion_cd <= 0:
            self._spawn_minions(2, p)
            self.minion_cd = (4.5, 4.0, 5.0)[phase - 1]
        self.attack_cd -= dt
        if phase == 3 and int(self.t / 2.2) % 2 == 0:
            if self.attack_cd <= 0:  # spiral stream
                self.spiral += 0.45
                o = self._origin()
                self.pending_bullets.append(EnemyBullet.angled(o, self.spiral + math.pi / 2, self.speed * 0.8))
                self.attack_cd = 0.13
            return
        if self.attack_cd > 0:
            return
        self.attack_n += 1
        if phase == 1:
            self._aim_fan(p, 1, 0)
            self.attack_cd = 1.0
        else:
            self._radial(12, offset=(self.attack_n % 2) * math.pi / 12)
            self.attack_cd = 1.6 if phase == 2 else 1.25

    def _attack_devourer(self, dt: float, p) -> None:
        phase = self.phase
        if self.landed:
            self._radial(10 + 2 * phase, speed=0.75)
        if self.charge_state in ("wind", "dash"):
            return
        self.attack_cd -= dt
        if self.attack_cd <= 0:
            self._aim_fan(p, 3 if phase == 1 else 5, 28 if phase == 1 else 44)
            self.attack_cd = (1.5, 1.4, 1.1)[phase - 1]

    def _attack_core(self, dt: float, p) -> None:
        phase = self.phase
        if phase >= 2:
            self.minion_cd -= dt
            if self.minion_cd <= 0:
                self._spawn_minions(2, p)
                self.minion_cd = 6.0
        self.attack_cd -= dt
        if phase == 3 and int(self.t / 2.5) % 2 == 0:
            if self.attack_cd <= 0:
                self.spiral += 0.4
                self.pending_bullets.append(EnemyBullet.angled(self._origin(), self.spiral + math.pi / 2, self.speed * 0.8))
                self.pending_bullets.append(EnemyBullet.angled(self._origin(), self.spiral + math.pi * 1.5, self.speed * 0.8))
                self.attack_cd = 0.18
            return
        if self.attack_cd > 0:
            return
        self.attack_n += 1
        step = self.attack_n % 3
        if step == 0:
            self._aim_fan(p, 5, 50)
        elif step == 1:
            self._radial(14, offset=self.attack_n * 0.2)
        else:
            self._fan_down(9, 110)
        self.attack_cd = 1.3 - 0.15 * phase

    # ------------------------------------------------------------ draw
    def draw(self, surf: pygame.Surface) -> None:
        col = self.type.color
        low = self.phase
        add_glow(surf, self.pos, int(self.radius * 2.3), col, 0.35 + 0.15 * (low - 1))
        if self.charge_state == "wind":
            add_glow(surf, self.pos, int(self.radius * 2.6), (255, 60, 80), 0.9)
        img = boss_sprite(self.type.key, self.radius)
        if self.type.key == "core":
            img = pygame.transform.rotate(img, self.t * 18)
        if self.flash > 0:
            img = img.copy()
            img.fill((110, 110, 110, 0), special_flags=pygame.BLEND_RGB_ADD)
        surf.blit(img, img.get_rect(center=self.pos))
