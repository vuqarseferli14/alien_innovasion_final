"""The player's ship: free 8-direction movement, dash, firing, buffs."""
from __future__ import annotations

import math
import random

import pygame

from .. import constants as C
from ..data import AMMO, ShipType
from ..graphics import add_glow, ship_sprite
from ..save import SaveData
from .projectiles import PlayerBullet

SIZE = 64


class Player:
    radius = 11

    def __init__(self, ship: ShipType, save: SaveData) -> None:
        self.ship = ship
        self.ammo = AMMO[ship.ammo]
        up = save.data["upgrades"]
        self.max_hp = ship.max_hp + up["hull"]
        self.hp = self.max_hp
        self.max_speed = ship.speed * (1 + 0.06 * up["engine"])
        self.damage_mult = 1 + 0.2 * up["cannon"]
        self.clip_bonus = up["clip"]
        self.magnet_radius = 70 + 45 * up["magnet"]

        self.pos = pygame.Vector2(C.WIDTH / 2, C.HEIGHT - 110)
        self.vel = pygame.Vector2()
        self.fire_cd = 0.0
        self.invuln = 0.0
        self.dash_t = 0.0
        self.dash_cd = 0.0
        self.dash_dir = pygame.Vector2(0, -1)
        self.buffs: dict[str, float] = {}
        self.alive = True
        self.tilt = 0.0
        self.thrust = 0.0
        self.age = 0.0
        self.ghosts: list[list] = []  # dash afterimages [pos, tilt, life]

    # ------------------------------------------------------------- buffs
    def has(self, key: str) -> bool:
        return key in self.buffs

    def add_buff(self, key: str, duration: float) -> None:
        self.buffs[key] = max(self.buffs.get(key, 0.0), duration)

    @property
    def max_bullets(self) -> int:
        n = self.ammo.max_on_screen + self.clip_bonus
        if self.has("ammo"):
            n += 3
        if self.has("triple"):
            n += 3
        return n

    @property
    def current_magnet(self) -> float:
        return self.magnet_radius * (3.2 if self.has("magnet") else 1.0)

    def heal(self, amount: int = 1) -> None:
        self.hp = min(self.max_hp, self.hp + amount)

    # ------------------------------------------------------------- update
    def update(self, dt: float, move: pygame.Vector2, firing: bool, dash: bool) -> None:
        self.age += dt
        for k in list(self.buffs):
            self.buffs[k] -= dt
            if self.buffs[k] <= 0:
                del self.buffs[k]
        self.fire_cd = max(0.0, self.fire_cd - dt)
        self.invuln = max(0.0, self.invuln - dt)
        self.dash_cd = max(0.0, self.dash_cd - dt)

        if dash and self.dash_cd <= 0 and self.dash_t <= 0:
            self.dash_t = C.DASH_TIME
            self.dash_cd = C.DASH_COOLDOWN
            self.dash_dir = move.normalize() if move.length_squared() > 0.01 else pygame.Vector2(0, -1)
            self.dash_started = True
        else:
            self.dash_started = False

        if self.dash_t > 0:
            self.dash_t -= dt
            self.vel = self.dash_dir * self.max_speed * C.DASH_SPEED_MULT
            self.ghosts.append([self.pos.copy(), self.tilt, 0.25])
        else:
            target = move * self.max_speed
            delta = target - self.vel
            dist = delta.length()
            step = C.PLAYER_ACCEL * dt
            if dist <= step:
                self.vel = target
            else:
                self.vel += delta / dist * step

        self.pos += self.vel * dt
        if self.pos.x < 28:
            self.pos.x, self.vel.x = 28, max(0, self.vel.x)
        elif self.pos.x > C.WIDTH - 28:
            self.pos.x, self.vel.x = C.WIDTH - 28, min(0, self.vel.x)
        if self.pos.y < C.PLAYER_TOP:
            self.pos.y, self.vel.y = C.PLAYER_TOP, max(0, self.vel.y)
        elif self.pos.y > C.PLAYER_BOTTOM:
            self.pos.y, self.vel.y = C.PLAYER_BOTTOM, min(0, self.vel.y)

        self.tilt += (-self.vel.x / max(1.0, self.max_speed) * 16 - self.tilt) * min(1.0, dt * 12)
        want_thrust = 0.55 + 0.45 * max(0.0, -self.vel.y / max(1.0, self.max_speed)) + 0.2 * abs(self.vel.x) / self.max_speed
        self.thrust += (want_thrust - self.thrust) * min(1.0, dt * 10)

        for g in self.ghosts:
            g[2] -= dt
        self.ghosts = [g for g in self.ghosts if g[2] > 0]

    # ------------------------------------------------------------- firing
    def _angles(self) -> list[float]:
        pattern = self.ammo.pattern
        if pattern == "spread":
            angles = [-14.0, 0.0, 14.0]
            if self.has("triple"):
                angles += [-28.0, 28.0]
        elif pattern == "homing":
            angles = [random.uniform(-14, 14)]
            if self.has("triple"):
                angles += [-26.0, 26.0]
        else:
            angles = [0.0]
            if self.has("triple"):
                angles += [-11.0, 11.0]
        return angles

    def try_fire(self, active_main: int) -> list[PlayerBullet]:
        """Fire a volley if the cooldown and the ammo limit allow it."""
        if not self.alive or self.fire_cd > 0:
            return []
        angles = self._angles()
        if active_main + len(angles) > self.max_bullets:
            return []
        self.fire_cd = self.ammo.cooldown / (2.0 if self.has("rapid") else 1.0)
        dmg = self.ammo.damage * self.damage_mult * (2.0 if self.has("power") else 1.0)
        homing = 3.4 if self.ammo.pattern == "homing" else 0.0
        radius = 7.0 if self.ammo.pattern in ("pierce", "homing") else 5.0
        return [PlayerBullet(self.pos.x, self.pos.y - 26, a, self.ammo.speed, dmg, self.ammo.color,
                             "main", self.ammo.pierce, homing, radius) for a in angles]

    # ------------------------------------------------------------- damage
    def take_hit(self) -> str:
        """Returns 'ignored', 'shield', 'hurt' or 'dead'."""
        if self.invuln > 0 or self.dash_t > 0 or not self.alive:
            return "ignored"
        if self.has("shield"):
            self.invuln = 0.3
            return "shield"
        self.hp -= 1
        self.invuln = C.HIT_INVULN
        if self.hp <= 0:
            self.alive = False
            return "dead"
        return "hurt"

    # ------------------------------------------------------------- draw
    def draw(self, surf: pygame.Surface) -> None:
        if not self.alive:
            return
        base = ship_sprite(self.ship.key, SIZE)
        for pos, tilt, life in self.ghosts:
            ghost = pygame.transform.rotate(base, tilt).copy()
            ghost.set_alpha(int(110 * life / 0.25))
            surf.blit(ghost, ghost.get_rect(center=pos))

        blink = self.invuln > 0 and not self.has("shield") and int(self.age * 14) % 2 == 0
        if blink:
            return

        # engine flame
        flick = 0.8 + 0.2 * math.sin(self.age * 60) + random.uniform(-0.1, 0.1)
        length = (12 + 20 * self.thrust) * flick
        fx, fy = self.pos.x, self.pos.y + 26
        add_glow(surf, (fx, fy + 6), 26, (30, 110, 255), 0.8)
        pygame.draw.polygon(surf, (40, 130, 255), [(fx - 7, fy), (fx + 7, fy), (fx, fy + length)])
        pygame.draw.polygon(surf, (200, 240, 255), [(fx - 3.5, fy), (fx + 3.5, fy), (fx, fy + length * 0.6)])

        img = pygame.transform.rotate(base, self.tilt)
        surf.blit(img, img.get_rect(center=self.pos))

        if self.has("shield"):
            remaining = self.buffs["shield"]
            flicker = remaining > 1.5 or int(self.age * 10) % 2 == 0
            if flicker:
                r = 42 + 2 * math.sin(self.age * 8)
                add_glow(surf, self.pos, 60, (60, 160, 255), 0.5)
                pygame.draw.circle(surf, (120, 220, 255), self.pos, r, 3)
