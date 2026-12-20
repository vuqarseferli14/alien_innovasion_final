"""Procedural graphics: every sprite is drawn in code (no image files needed)."""
from __future__ import annotations

import math
import random

import pygame

from . import constants as C
from .data import ALIENS, BOSSES, BUFFS, HELPERS, SHIPS

_cache: dict = {}

SS = 4  # supersampling factor for sprites


def cached(key, factory):
    if key not in _cache:
        _cache[key] = factory()
    return _cache[key]


def make_surface(w: int, h: int) -> pygame.Surface:
    return pygame.Surface((int(w), int(h)), pygame.SRCALPHA)


def lerp(a: float, b: float, t: float) -> float:
    return a + (b - a) * t


def lerp_color(a, b, t: float):
    t = max(0.0, min(1.0, t))
    return (int(lerp(a[0], b[0], t)), int(lerp(a[1], b[1], t)), int(lerp(a[2], b[2], t)))


def scale_color(c, f: float):
    return (max(0, min(255, int(c[0] * f))), max(0, min(255, int(c[1] * f))), max(0, min(255, int(c[2] * f))))


def vgradient(w: int, h: int, top, bottom) -> pygame.Surface:
    s = pygame.Surface((w, h))
    for y in range(h):
        pygame.draw.line(s, lerp_color(top, bottom, y / max(1, h - 1)), (0, y), (w, y))
    return s


def glow(radius: int, color, intensity: float = 1.0) -> pygame.Surface:
    """Opaque radial gradient meant for BLEND_ADD blits."""
    key = ("glow", radius, tuple(color), round(intensity, 2))

    def make():
        s = pygame.Surface((radius * 2, radius * 2))
        for r in range(radius, 0, -1):
            f = (1 - r / radius) ** 2 * intensity
            pygame.draw.circle(s, scale_color(color, f), (radius, radius), r)
        return s

    return cached(key, make)


def add_glow(surf: pygame.Surface, pos, radius: int, color, intensity: float = 1.0) -> None:
    g = glow(int(radius), color, intensity)
    surf.blit(g, (pos[0] - radius, pos[1] - radius), special_flags=pygame.BLEND_ADD)


def make_background(w: int = C.WIDTH, h: int = C.HEIGHT) -> pygame.Surface:
    def make():
        bg = vgradient(w, h, (2, 3, 10), (6, 17, 50))
        rng = random.Random(7)
        for _ in range(6):
            r = rng.randint(180, 340)
            col = (rng.randint(8, 22), rng.randint(40, 90), rng.randint(120, 210))
            g = glow(r, col, 0.22)
            bg.blit(g, (rng.randint(-r // 2, w - r), rng.randint(-r // 2, h - r)),
                    special_flags=pygame.BLEND_ADD)
        return bg

    return cached(("bg", w, h), make)


class Starfield:
    """Three-layer parallax starfield tinted blue."""

    def __init__(self, w: int = C.WIDTH, h: int = C.HEIGHT, n: int = 120, seed: int = 0,
                 tint=(170, 205, 255)) -> None:
        rng = random.Random(seed)
        self.w, self.h, self.tint = w, h, tint
        self.stars = []
        for i in range(n):
            layer = i % 3
            self.stars.append([rng.uniform(0, w), rng.uniform(0, h),
                               (22, 55, 120)[layer], (1, 2, 2)[layer], (0.45, 0.75, 1.0)[layer]])

    def update(self, dt: float, speed_mult: float = 1.0) -> None:
        for s in self.stars:
            s[1] += s[2] * dt * speed_mult
            if s[1] > self.h:
                s[1] -= self.h
                s[0] = random.uniform(0, self.w)

    def draw(self, surf: pygame.Surface) -> None:
        for x, y, _spd, size, bright in self.stars:
            surf.fill(scale_color(self.tint, bright), (int(x), int(y), size, size))


# --------------------------------------------------------------------------- helpers
def _poly(s, color, pts, size, width=0):
    pygame.draw.polygon(s, color, [(x * size, y * size) for x, y in pts], width)


def _ellipse(s, color, cx, cy, rw, rh, size, width=0):
    r = pygame.Rect(0, 0, rw * 2 * size, rh * 2 * size)
    r.center = (cx * size, cy * size)
    pygame.draw.ellipse(s, color, r, width)


def _finish(s: pygame.Surface, size: int) -> pygame.Surface:
    return pygame.transform.smoothscale(s, (size, size))


# --------------------------------------------------------------------------- ships
_SHIP_SHAPES = {
    "starling": [(.5, .02), (.62, .35), (.96, .78), (.96, .93), (.66, .80), (.58, .98),
                 (.42, .98), (.34, .80), (.04, .93), (.04, .78), (.38, .35)],
    "viper": [(.5, .0), (.58, .30), (.70, .50), (1.0, .96), (.62, .82), (.55, 1.0),
              (.45, 1.0), (.38, .82), (0.0, .96), (.30, .50), (.42, .30)],
    "titan": [(.5, .04), (.66, .2), (.72, .5), (.98, .62), (.98, .90), (.72, .86), (.62, 1.0),
              (.38, 1.0), (.28, .86), (.02, .90), (.02, .62), (.28, .5), (.34, .2)],
    "specter": [(.5, .0), (.70, .55), (1.0, .92), (.70, .84), (.5, .70), (.30, .84),
                (0.0, .92), (.30, .55)],
}


def ship_sprite(key: str, size: int = 64) -> pygame.Surface:
    def make():
        big = size * SS
        s = make_surface(big, big)
        st = SHIPS[key]
        pts = _SHIP_SHAPES[key]
        _poly(s, st.color, pts, big)
        # shaded right half for depth
        half = [(max(.5, x), y) for x, y in pts]
        _poly(s, scale_color(st.color, 0.7), [(.5, pts[0][1])] + [p for p in half if p[0] >= .5] + [(.5, .97)], big)
        _poly(s, st.accent, pts, big, width=SS * 2)
        if key == "starling":
            _poly(s, st.accent, [(.5, .3), (.56, .62), (.5, .78), (.44, .62)], big)
            _ellipse(s, (20, 40, 90), .5, .42, .06, .11, big)
        elif key == "viper":
            _poly(s, st.accent, [(.5, .12), (.55, .5), (.5, .86), (.45, .5)], big)
            pygame.draw.line(s, st.accent, (.2 * big, .84 * big), (.4 * big, .6 * big), SS * 2)
            pygame.draw.line(s, st.accent, (.8 * big, .84 * big), (.6 * big, .6 * big), SS * 2)
        elif key == "titan":
            for cx in (.17, .83):
                pygame.draw.rect(s, scale_color(st.color, 1.3), (cx * big - SS * 5, .5 * big, SS * 10, .3 * big),
                                 border_radius=SS * 3)
            _ellipse(s, (14, 20, 70), .5, .4, .09, .14, big)
            _ellipse(s, st.accent, .5, .62, .1, .06, big)
        else:  # specter
            _ellipse(s, st.accent, .5, .52, .06, .1, big)
            add = make_surface(big, big)
            pygame.draw.circle(add, (*st.accent, 90), (.5 * big, .52 * big), .15 * big)
            s.blit(add, (0, 0))
        return _finish(s, size)

    return cached(("ship", key, size), make)


def helper_sprite(key: str, size: int = 28) -> pygame.Surface:
    def make():
        big = size * SS
        s = make_surface(big, big)
        col = HELPERS[key].color
        if key == "shield":
            pts = [(.5, .05), (.9, .28), (.9, .72), (.5, .95), (.1, .72), (.1, .28)]
            _poly(s, scale_color(col, 0.45), pts, big)
            _poly(s, col, pts, big, width=SS * 2)
            pygame.draw.circle(s, col, (.5 * big, .5 * big), .16 * big)
        else:
            body = [(.5, .02), (.68, .3), (.68, .78), (.32, .78), (.32, .3)]
            _poly(s, scale_color(col, 0.55), body, big)
            _poly(s, col, body, big, width=SS * 2)
            _poly(s, col, [(.32, .6), (.1, .92), (.32, .8)], big)
            _poly(s, col, [(.68, .6), (.9, .92), (.68, .8)], big)
            _ellipse(s, C.ICE, .5, .38, .08, .1, big)
        return _finish(s, size)

    return cached(("helper", key, size), make)


# --------------------------------------------------------------------------- aliens
def alien_frames(key: str, radius: int) -> list[pygame.Surface]:
    """Two animation frames for an alien of the given collision radius."""
    def make():
        size = int(radius * 2.7)
        out = []
        for frame in (0, 1):
            big = size * SS
            s = make_surface(big, big)
            col = ALIENS[key].color
            dark = scale_color(col, 0.45)
            leg = (-1, 1)[frame] * 0.045
            if key == "drone":
                _ellipse(s, dark, .5, .5, .30, .26, big)
                _ellipse(s, col, .5, .46, .27, .22, big)
                for sx in (-1, 1):
                    pygame.draw.line(s, col, ((.5 + sx * .12) * big, .6 * big),
                                     ((.5 + sx * (.30 + leg)) * big, .82 * big), SS * 3)
                    pygame.draw.line(s, col, ((.5 + sx * .06) * big, .66 * big),
                                     ((.5 + sx * (.16 - leg)) * big, .88 * big), SS * 3)
                    _ellipse(s, (6, 10, 30), .5 + sx * .1, .44, .05, .07, big)
                    pygame.draw.line(s, col, ((.5 + sx * .1) * big, .28 * big),
                                     ((.5 + sx * .2) * big, .14 * big), SS * 2)
            elif key == "shooter":
                _poly(s, dark, [(.5, .12), (.82, .45), (.9, .72), (.1, .72), (.18, .45)], big)
                _poly(s, col, [(.5, .17), (.76, .45), (.82, .66), (.18, .66), (.24, .45)], big)
                pygame.draw.rect(s, dark, (.44 * big, .66 * big, .12 * big, (.2 + leg) * big), border_radius=SS * 2)
                for sx in (-1, 1):
                    _ellipse(s, (6, 10, 30), .5 + sx * .12, .46, .055, .07, big)
                    pygame.draw.line(s, col, ((.5 + sx * .3) * big, .66 * big),
                                     ((.5 + sx * (.38 + leg)) * big, .86 * big), SS * 3)
            elif key == "tank":
                _poly(s, dark, [(.2, .2), (.8, .2), (.95, .5), (.8, .85), (.2, .85), (.05, .5)], big)
                _poly(s, col, [(.25, .26), (.75, .26), (.87, .5), (.75, .78), (.25, .78), (.13, .5)], big)
                pygame.draw.rect(s, dark, (.3 * big, .36 * big, .4 * big, .12 * big), border_radius=SS * 2)
                for sx in (-1, 1):
                    _ellipse(s, (255, 240, 200), .5 + sx * .13, .55, .05, .06, big)
                    pygame.draw.rect(s, dark, ((.5 + sx * .38 - .04) * big, (.72 + leg) * big, .08 * big, .2 * big))
            else:  # minion
                _ellipse(s, col, .5, .55, .24, .22, big)
                for sx in (-1, 1):
                    _poly(s, scale_color(col, 0.7),
                          [(.5 + sx * .1, .5), (.5 + sx * .42, .3 + leg), (.5 + sx * .3, .66)], big)
                    _ellipse(s, (6, 10, 30), .5 + sx * .08, .52, .04, .05, big)
            out.append(pygame.transform.smoothscale(s, (size, size)))
        return out

    return cached(("alien", key, radius), make)


# --------------------------------------------------------------------------- bosses
def boss_sprite(key: str, radius: int) -> pygame.Surface:
    def make():
        size = int(radius * 2.6)
        big = size * SS
        s = make_surface(big, big)
        bt = next(b for b in BOSSES if b.key == key)
        col, acc = bt.color, bt.accent
        dark = scale_color(col, 0.45)
        if key == "warden":
            _poly(s, dark, [(.5, .06), (.86, .26), (.95, .7), (.7, .93), (.3, .93), (.05, .7), (.14, .26)], big)
            _poly(s, col, [(.5, .12), (.8, .3), (.88, .66), (.66, .86), (.34, .86), (.12, .66), (.2, .3)], big)
            _poly(s, acc, [(.5, .12), (.8, .3), (.88, .66), (.66, .86), (.34, .86), (.12, .66), (.2, .3)], big, SS * 3)
            for sx in (-1, 1):
                pygame.draw.rect(s, dark, ((.5 + sx * .36 - .05) * big, .6 * big, .1 * big, .3 * big), border_radius=SS * 3)
            pygame.draw.circle(s, (8, 14, 40), (.5 * big, .48 * big), .16 * big)
            pygame.draw.circle(s, acc, (.5 * big, .48 * big), .1 * big)
            pygame.draw.circle(s, C.WHITE, (.5 * big, .48 * big), .04 * big)
        elif key == "queen":
            for sx in (-1, 1):
                _poly(s, dark, [(.5 + sx * .1, .5), (.5 + sx * .48, .2), (.5 + sx * .46, .62), (.5 + sx * .15, .72)], big)
                _poly(s, col, [(.5 + sx * .12, .52), (.5 + sx * .42, .27), (.5 + sx * .4, .58), (.5 + sx * .16, .67)], big)
            _ellipse(s, dark, .5, .55, .24, .32, big)
            _ellipse(s, col, .5, .53, .2, .28, big)
            for i, dx in enumerate((-.14, -.07, 0, .07, .14)):
                h = .13 if i % 2 == 0 else .09
                _poly(s, acc, [(.5 + dx - .03, .26), (.5 + dx, .26 - h), (.5 + dx + .03, .26)], big)
            for sx in (-1, 1):
                _ellipse(s, (255, 230, 255), .5 + sx * .09, .5, .05, .07, big)
                _ellipse(s, (60, 10, 90), .5 + sx * .09, .51, .025, .045, big)
        elif key == "devourer":
            pygame.draw.circle(s, dark, (.5 * big, .5 * big), .42 * big)
            pygame.draw.circle(s, col, (.5 * big, .48 * big), .37 * big)
            pygame.draw.ellipse(s, (20, 4, 12), (.22 * big, .5 * big, .56 * big, .3 * big))
            for i in range(7):
                x = .26 + i * .08
                _poly(s, C.ICE, [(x, .5), (x + .04, .5), (x + .02, .62)], big)
                _poly(s, C.ICE, [(x, .8), (x + .04, .8), (x + .02, .68)], big)
            for sx in (-1, 1):
                _ellipse(s, (255, 240, 120), .5 + sx * .15, .32, .06, .05, big)
                _ellipse(s, (30, 4, 8), .5 + sx * .15, .32, .025, .04, big)
        else:  # core
            pygame.draw.circle(s, dark, (.5 * big, .5 * big), .42 * big)
            pygame.draw.circle(s, col, (.5 * big, .5 * big), .34 * big)
            for k in range(8):
                a = k * math.pi / 4
                _poly(s, acc, [(.5 + math.cos(a - .12) * .34, .5 + math.sin(a - .12) * .34),
                               (.5 + math.cos(a) * .47, .5 + math.sin(a) * .47),
                               (.5 + math.cos(a + .12) * .34, .5 + math.sin(a + .12) * .34)], big)
            pygame.draw.circle(s, (6, 12, 40), (.5 * big, .5 * big), .2 * big)
            pygame.draw.circle(s, acc, (.5 * big, .5 * big), .13 * big)
            pygame.draw.circle(s, C.WHITE, (.5 * big, .5 * big), .06 * big)
        return pygame.transform.smoothscale(s, (size, size))

    return cached(("boss", key, radius), make)


# --------------------------------------------------------------------------- pickups
def bubble_sprite(buff_key: str, radius: int = 22) -> pygame.Surface:
    def make():
        size = radius * 2 + 8
        big = size * SS
        s = make_surface(big, big)
        col = BUFFS[buff_key].color
        c = (big // 2, big // 2)
        pygame.draw.circle(s, (*col, 55), c, radius * SS)
        pygame.draw.circle(s, (*col, 230), c, radius * SS, SS * 3)
        pygame.draw.arc(s, (255, 255, 255, 200), pygame.Rect(c[0] - radius * SS * .72, c[1] - radius * SS * .72,
                                                             radius * SS * 1.44, radius * SS * 1.44),
                        math.radians(110), math.radians(170), SS * 3)
        s = pygame.transform.smoothscale(s, (size, size))
        from .ui import get_font
        font = get_font(int(radius * 1.3))
        txt = font.render(BUFFS[buff_key].glyph, True, (255, 255, 255))
        s.blit(txt, txt.get_rect(center=(size // 2, size // 2 + 1)))
        return s

    return cached(("bubble", buff_key, radius), make)


def coin_frames(radius: int = 10) -> list[pygame.Surface]:
    def make():
        frames = []
        size = radius * 2 + 4
        for i in range(8):
            w = max(2, int(abs(math.cos(i / 8 * math.pi)) * radius * 2))
            s = make_surface(size * SS, size * SS)
            rect = pygame.Rect(0, 0, w * SS, radius * 2 * SS)
            rect.center = (size * SS // 2, size * SS // 2)
            pygame.draw.ellipse(s, (180, 120, 20), rect)
            inner = rect.inflate(-SS * 4, -SS * 4)
            if inner.width > 2:
                pygame.draw.ellipse(s, C.GOLD, inner)
                if inner.width > SS * 8:
                    pygame.draw.ellipse(s, (255, 235, 150), inner.inflate(-inner.width * .5, -inner.height * .5))
            frames.append(pygame.transform.smoothscale(s, (size, size)))
        return frames

    return cached(("coin", radius), make)


def heart_sprite(size: int = 22, filled: bool = True) -> pygame.Surface:
    def make():
        big = size * SS
        s = make_surface(big, big)
        col = C.RED if filled else (60, 70, 100)
        r = .26 * big
        pygame.draw.circle(s, col, (.3 * big, .34 * big), r)
        pygame.draw.circle(s, col, (.7 * big, .34 * big), r)
        _poly(s, col, [(.06, .42), (.94, .42), (.5, .92)], big)
        if filled:
            pygame.draw.circle(s, (255, 190, 200), (.24 * big, .28 * big), .06 * big)
        return _finish(s, size)

    return cached(("heart", size, filled), make)
