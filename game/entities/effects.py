"""Particles and floating text."""
from __future__ import annotations

import math
import random

import pygame

from .. import constants as C
from ..ui import draw_text


class ParticleSystem:
    def __init__(self) -> None:
        # [x, y, vx, vy, life, max_life, color, size]
        self.items: list[list] = []

    def burst(self, pos, color, n: int = 18, speed=(60, 260), life=(0.3, 0.8), size=(2, 4)) -> None:
        for _ in range(n):
            a = random.uniform(0, math.tau)
            sp = random.uniform(*speed)
            lf = random.uniform(*life)
            self.items.append([pos[0], pos[1], math.cos(a) * sp, math.sin(a) * sp, lf, lf, color,
                               random.uniform(*size)])

    def trail(self, pos, color, vel=(0, 90)) -> None:
        self.items.append([pos[0] + random.uniform(-2, 2), pos[1], vel[0] + random.uniform(-10, 10), vel[1],
                           0.3, 0.3, color, 2.5])

    def update(self, dt: float) -> None:
        keep = []
        for p in self.items:
            p[4] -= dt
            if p[4] > 0:
                p[0] += p[2] * dt
                p[1] += p[3] * dt
                p[2] *= 1 - min(1.0, 2.2 * dt)
                p[3] *= 1 - min(1.0, 2.2 * dt)
                keep.append(p)
        self.items = keep[-700:]

    def draw(self, surf: pygame.Surface) -> None:
        for x, y, _vx, _vy, life, max_life, color, size in self.items:
            f = life / max_life
            col = (int(color[0] * f), int(color[1] * f), int(color[2] * f))
            pygame.draw.circle(surf, col, (int(x), int(y)), max(1, int(size * (0.4 + 0.6 * f))))


class FloatingTexts:
    def __init__(self) -> None:
        self.items: list[list] = []  # [x, y, text, color, life, size]

    def add(self, pos, text: str, color=C.WHITE, size: int = 26, life: float = 1.0) -> None:
        self.items.append([pos[0], pos[1], text, color, life, size, life])

    def update(self, dt: float) -> None:
        for t in self.items:
            t[1] -= 38 * dt
            t[4] -= dt
        self.items = [t for t in self.items if t[4] > 0]

    def draw(self, surf: pygame.Surface) -> None:
        for x, y, text, color, life, size, max_life in self.items:
            alpha = int(255 * min(1.0, life / (max_life * 0.5)))
            draw_text(surf, text, size, color, (x, y), alpha=alpha)
