"""Player and enemy projectiles."""
from __future__ import annotations

import math

import pygame

from .. import constants as C
from ..graphics import add_glow

_PLAYER_BULLET_IDS = 0


class PlayerBullet:
    """Shots fired by the ship (kind='main') or by helper rockets (kind='helper')."""

    def __init__(self, x: float, y: float, angle_deg: float, speed: float, damage: float, color,
                 kind: str = "main", pierce: int = 0, homing: float = 0.0, radius: float = 5.0) -> None:
        a = math.radians(angle_deg)
        self.pos = pygame.Vector2(x, y)
        self.vel = pygame.Vector2(math.sin(a), -math.cos(a)) * speed
        self.speed = speed
        self.damage = damage
        self.color = color
        self.kind = kind
        self.pierce = pierce
        self.homing = homing  # max turn rate in rad/s (0 = straight)
        self.radius = radius
        self.hit: set[int] = set()
        self.dead = False
        self.target = None
        self._retarget = 0.0

    def update(self, dt: float, targets: list) -> None:
        if self.homing > 0:
            self._retarget -= dt
            if self.target is None or getattr(self.target, "dead", False) or self._retarget <= 0:
                self._retarget = 0.25
                self.target = self._nearest(targets)
            if self.target is not None:
                to = self.target.pos - self.pos
                if to.length_squared() > 1:
                    cur = math.atan2(self.vel.y, self.vel.x)
                    want = math.atan2(to.y, to.x)
                    diff = (want - cur + math.pi) % math.tau - math.pi
                    cur += max(-self.homing * dt, min(self.homing * dt, diff))
                    self.vel.update(math.cos(cur) * self.speed, math.sin(cur) * self.speed)
        self.pos += self.vel * dt
        if self.pos.y < -30 or self.pos.y > C.HEIGHT + 30 or self.pos.x < -30 or self.pos.x > C.WIDTH + 30:
            self.dead = True

    def _nearest(self, targets):
        best, best_d = None, 1e12
        for t in targets:
            if getattr(t, "dead", False):
                continue
            d = (t.pos - self.pos).length_squared()
            if d < best_d:
                best, best_d = t, d
        return best

    def draw(self, surf: pygame.Surface) -> None:
        p = self.pos
        d = self.vel.normalize() if self.vel.length_squared() else pygame.Vector2(0, -1)
        length = 16 if self.kind == "main" else 9
        tail = p - d * length
        add_glow(surf, p, 16 if self.kind == "main" else 10, self.color, 0.9)
        width = max(2, int(self.radius * 0.9))
        pygame.draw.line(surf, self.color, tail, p, width + 2)
        pygame.draw.line(surf, (255, 255, 255), tail.lerp(p, 0.4), p, max(1, width - 1))


class EnemyBullet:
    def __init__(self, x: float, y: float, vx: float, vy: float, radius: float = 6.0,
                 color=(255, 90, 120)) -> None:
        self.pos = pygame.Vector2(x, y)
        self.vel = pygame.Vector2(vx, vy)
        self.radius = radius
        self.color = color
        self.dead = False

    @classmethod
    def aimed(cls, origin, target, speed: float, jitter: float = 0.0, **kw) -> "EnemyBullet":
        a = math.atan2(target[1] - origin[1], target[0] - origin[0]) + jitter
        return cls(origin[0], origin[1], math.cos(a) * speed, math.sin(a) * speed, **kw)

    @classmethod
    def angled(cls, origin, angle: float, speed: float, **kw) -> "EnemyBullet":
        return cls(origin[0], origin[1], math.cos(angle) * speed, math.sin(angle) * speed, **kw)

    def update(self, dt: float) -> None:
        self.pos += self.vel * dt
        if self.pos.y < -60 or self.pos.y > C.HEIGHT + 60 or self.pos.x < -60 or self.pos.x > C.WIDTH + 60:
            self.dead = True

    def draw(self, surf: pygame.Surface) -> None:
        add_glow(surf, self.pos, int(self.radius * 3), self.color, 0.8)
        pygame.draw.circle(surf, self.color, self.pos, self.radius)
        pygame.draw.circle(surf, (255, 235, 235), self.pos, max(2, self.radius * 0.5))
