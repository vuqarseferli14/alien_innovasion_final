"""Mini helper rockets that orbit the ship."""
from __future__ import annotations

import math

import pygame

from ..data import HELPERS, helper_cooldown, helper_damage
from ..graphics import add_glow, helper_sprite
from .projectiles import EnemyBullet, PlayerBullet

BLOCK_RADIUS = 36


class Helper:
    def __init__(self, kind: str, level: int, index: int, total: int, origin) -> None:
        self.kind = kind
        self.type = HELPERS[kind]
        self.level = level
        self.index = index
        self.total = max(1, total)
        self.pos = pygame.Vector2(origin)
        self.cd = 0.4 + 0.25 * index  # stagger so helpers do not fire in unison
        self.recharge = 0.0  # guard drone only
        self.flash = 0.0
        self.age = 0.0

    @property
    def ready(self) -> bool:
        return self.recharge <= 0

    def update(self, dt: float, owner, enemies_present: bool, drive: bool) -> list[PlayerBullet]:
        self.age += dt
        self.flash = max(0.0, self.flash - dt)
        ang = self.age * 1.9 + math.tau * self.index / self.total
        target = pygame.Vector2(owner.x + math.cos(ang) * 60, owner.y + 6 + math.sin(ang) * 30)
        self.pos += (target - self.pos) * min(1.0, dt * 10)

        shots: list[PlayerBullet] = []
        if self.kind == "shield":
            self.recharge = max(0.0, self.recharge - dt)
            return shots
        self.cd -= dt
        if self.cd <= 0 and enemies_present:
            self.cd = helper_cooldown(self.type, self.level) / (2.0 if drive else 1.0)
            dmg = helper_damage(self.type, self.level)
            if self.kind == "gun":
                shots.append(PlayerBullet(self.pos.x, self.pos.y - 12, 0, 640, dmg, self.type.color,
                                          "helper", radius=3.5))
            else:
                shots.append(PlayerBullet(self.pos.x, self.pos.y - 12, 0, 380, dmg, self.type.color,
                                          "helper", homing=5.0, radius=4.5))
            self.flash = 0.08
        return shots

    def try_block(self, bullets: list[EnemyBullet]) -> EnemyBullet | None:
        """Guard drone: destroy one enemy bullet inside its radius, then recharge."""
        if self.kind != "shield" or not self.ready:
            return None
        for b in bullets:
            if not b.dead and (b.pos - self.pos).length_squared() < (BLOCK_RADIUS + b.radius) ** 2:
                self.recharge = helper_cooldown(self.type, self.level)
                self.flash = 0.2
                return b
        return None

    def draw(self, surf: pygame.Surface) -> None:
        col = self.type.color
        add_glow(surf, self.pos, 22, col, 0.35 + 3 * self.flash)
        if self.kind != "shield":
            add_glow(surf, (self.pos.x, self.pos.y + 12), 12, (40, 120, 255), 0.7)
        img = helper_sprite(self.kind, 28)
        surf.blit(img, img.get_rect(center=self.pos))
        if self.kind == "shield" and self.ready:
            pygame.draw.circle(surf, col, self.pos, BLOCK_RADIUS, 1)
