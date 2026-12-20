"""Coins and buff bubbles."""
from __future__ import annotations

import math
import random

import pygame

from .. import constants as C
from ..data import BUFFS
from ..graphics import add_glow, bubble_sprite, coin_frames


def random_buff(rng: random.Random | None = None) -> str:
    rng = rng or random
    keys = list(BUFFS)
    return rng.choices(keys, weights=[BUFFS[k].weight for k in keys])[0]


class Coin:
    radius = 12

    def __init__(self, x: float, y: float, value: int = 1) -> None:
        self.pos = pygame.Vector2(x, y)
        self.vel = pygame.Vector2(random.uniform(-70, 70), random.uniform(-120, -30))
        self.value = value
        self.age = random.uniform(0, 2)
        self.dead = False

    def update(self, dt: float, player_pos, magnet_radius: float) -> None:
        self.age += dt
        to = player_pos - self.pos
        dist = to.length()
        if dist < magnet_radius and dist > 1:
            pull = 520 * (1 - dist / (magnet_radius * 1.15))
            self.vel += to / dist * (700 + pull) * dt
            self.vel *= 1 - min(1.0, 3.0 * dt)
        else:
            self.vel.y = min(self.vel.y + 260 * dt, 110)
            self.vel.x *= 1 - min(1.0, 1.5 * dt)
        self.pos += self.vel * dt
        if self.pos.y > C.HEIGHT + 30:
            self.dead = True

    def draw(self, surf: pygame.Surface) -> None:
        frames = coin_frames(10 if self.value < 5 else 14)
        img = frames[int(self.age * 10) % len(frames)]
        add_glow(surf, self.pos, 18, (150, 100, 10), 0.7)
        surf.blit(img, img.get_rect(center=self.pos))


class Bubble:
    """A floating bubble holding a buff."""
    radius = 22

    def __init__(self, x: float, y: float, kind: str) -> None:
        self.pos = pygame.Vector2(x, y)
        self.base_x = x
        self.kind = kind
        self.t = random.uniform(0, 6)
        self.dead = False

    def update(self, dt: float) -> None:
        self.t += dt
        self.pos.y += 64 * dt
        self.pos.x = self.base_x + math.sin(self.t * 2.2) * 26
        if self.pos.y > C.HEIGHT + 40:
            self.dead = True

    def draw(self, surf: pygame.Surface) -> None:
        col = BUFFS[self.kind].color
        pulse = 1 + 0.06 * math.sin(self.t * 5)
        add_glow(surf, self.pos, int(34 * pulse), col, 0.55)
        img = bubble_sprite(self.kind, self.radius)
        if abs(pulse - 1) > 0.001:
            size = int(img.get_width() * pulse)
            img = pygame.transform.smoothscale(img, (size, size))
        surf.blit(img, img.get_rect(center=self.pos))
