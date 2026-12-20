"""Small UI toolkit: fonts, text drawing, Button, Slider."""
from __future__ import annotations

from collections.abc import Callable

import pygame

from . import constants as C
from .graphics import cached, lerp_color, make_surface

_fonts: dict[int, pygame.font.Font] = {}


def get_font(size: int) -> pygame.font.Font:
    if size not in _fonts:
        _fonts[size] = pygame.font.Font(None, size)
    return _fonts[size]


def draw_text(surf: pygame.Surface, text: str, size: int, color, pos, anchor: str = "center",
              shadow=(0, 0, 0), alpha: int | None = None) -> pygame.Rect:
    font = get_font(size)
    img = font.render(str(text), True, color)
    if alpha is not None:
        img.set_alpha(alpha)
    rect = img.get_rect()
    setattr(rect, anchor, pos)
    if shadow is not None:
        sh = font.render(str(text), True, shadow)
        if alpha is not None:
            sh.set_alpha(alpha)
        surf.blit(sh, rect.move(2, 2))
    surf.blit(img, rect)
    return rect


def wrap_text(text: str, size: int, max_width: int) -> list[str]:
    font = get_font(size)
    lines: list[str] = []
    for paragraph in text.split("\n"):
        words = paragraph.split()
        if not words:
            lines.append("")
            continue
        cur = words[0]
        for w in words[1:]:
            if font.size(cur + " " + w)[0] <= max_width:
                cur += " " + w
            else:
                lines.append(cur)
                cur = w
        lines.append(cur)
    return lines


def draw_glow_text(surf: pygame.Surface, text: str, size: int, color, glow_color, pos, anchor="center") -> None:
    """Neon title text: soft blue halo + crisp top layer."""
    font = get_font(size)
    img = font.render(text, True, glow_color)
    rect = img.get_rect()
    setattr(rect, anchor, pos)
    # Build the halo on an OPAQUE black surface so BLEND_ADD only adds the glow itself.
    halo = pygame.Surface((rect.w + 40, rect.h + 40))
    halo.fill((0, 0, 0))
    for dx, dy, a in ((-3, 0, 40), (3, 0, 40), (0, -3, 40), (0, 3, 40), (-6, 0, 22), (6, 0, 22), (0, -6, 22), (0, 6, 22),
                      (-9, 0, 12), (9, 0, 12), (0, -9, 12), (0, 9, 12)):
        tmp = img.copy()
        tmp.set_alpha(a)
        halo.blit(tmp, (20 + dx, 20 + dy))
    surf.blit(halo, (rect.x - 20, rect.y - 20), special_flags=pygame.BLEND_ADD)
    surf.blit(font.render(text, True, (0, 0, 0)), rect.move(3, 4))
    surf.blit(font.render(text, True, color), rect)


def panel(surf: pygame.Surface, rect, fill=(8, 16, 42), border=(30, 80, 200), width: int = 2,
          radius: int = 10, alpha: int | None = None) -> None:
    rect = pygame.Rect(rect)
    if alpha is not None:
        tmp = make_surface(rect.w, rect.h)
        pygame.draw.rect(tmp, (*fill, alpha), tmp.get_rect(), border_radius=radius)
        surf.blit(tmp, rect)
    else:
        pygame.draw.rect(surf, fill, rect, border_radius=radius)
    if width:
        pygame.draw.rect(surf, border, rect, width, border_radius=radius)


def _button_glow(w: int, h: int, level: int) -> pygame.Surface:
    """Soft halo for BLEND_ADD. Opaque on purpose (alpha is ignored by additive blits)."""
    def make():
        s = pygame.Surface((w + 48, h + 48))
        s.fill((0, 0, 0))
        k = level / 8.0
        for i, f in enumerate((0.05, 0.09, 0.14, 0.2)):
            col = (int(40 * f * k * 3), int(130 * f * k * 3), int(255 * f * k * 3))
            pygame.draw.rect(s, col, pygame.Rect(0, 0, w + 48, h + 48).inflate(-i * 10, -i * 10), border_radius=18)
        return s

    return cached(("btnglow", w, h, level), make)


class Button:
    """Neon-blue button with hover glow. Works with mouse and keyboard focus."""

    def __init__(self, rect, text: str, on_click: Callable[[], None] | None = None, size: int = 34,
                 enabled: bool = True, danger: bool = False) -> None:
        self.rect = pygame.Rect(rect)
        self.text = text
        self.on_click = on_click
        self.size = size
        self.enabled = enabled
        self.danger = danger
        self.focused = False
        self.hover = 0.0
        self.hovered = False

    def update(self, dt: float, mouse_pos) -> None:
        self.hovered = self.enabled and self.rect.collidepoint(mouse_pos)
        target = 1.0 if (self.hovered or self.focused) and self.enabled else 0.0
        self.hover += (target - self.hover) * min(1.0, dt * 14)

    def click(self) -> bool:
        if self.enabled and self.on_click:
            self.on_click()
            return True
        return False

    def handle_event(self, event: pygame.event.Event) -> bool:
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1 and self.rect.collidepoint(event.pos):
            return self.click()
        return False

    def draw(self, surf: pygame.Surface) -> None:
        h = self.hover
        if not self.enabled:
            fill, border, tcol = (9, 13, 28), (34, 44, 74), (82, 94, 124)
        elif self.danger:
            fill = lerp_color((34, 10, 22), (80, 20, 40), h)
            border = lerp_color((160, 50, 80), (255, 110, 130), h)
            tcol = lerp_color((255, 170, 180), C.WHITE, h)
        else:
            fill = lerp_color((8, 16, 42), (16, 44, 120), h)
            border = lerp_color((34, 88, 210), C.CYAN, h)
            tcol = lerp_color((170, 205, 255), C.WHITE, h)
        if h > 0.04 and self.enabled:
            g = _button_glow(self.rect.w, self.rect.h, max(1, int(round(h * 8))))
            surf.blit(g, (self.rect.x - 24, self.rect.y - 24), special_flags=pygame.BLEND_ADD)
        panel(surf, self.rect, fill, border, 2, 10)
        if self.focused and self.enabled:
            cy = self.rect.centery
            pygame.draw.polygon(surf, C.CYAN, [(self.rect.x + 12, cy - 7), (self.rect.x + 12, cy + 7), (self.rect.x + 22, cy)])
        draw_text(surf, self.text, self.size, tcol, self.rect.center, shadow=(0, 0, 10))


class Slider:
    """Horizontal 0..1 slider."""

    def __init__(self, rect, value: float, on_change: Callable[[float], None],
                 on_release: Callable[[], None] | None = None) -> None:
        self.rect = pygame.Rect(rect)
        self.value = max(0.0, min(1.0, value))
        self.on_change = on_change
        self.on_release = on_release
        self.dragging = False
        self.focused = False

    def _set_from_x(self, x: int) -> None:
        v = (x - self.rect.x) / max(1, self.rect.w)
        self.set(v)

    def set(self, v: float) -> None:
        v = max(0.0, min(1.0, v))
        if abs(v - self.value) > 1e-6:
            self.value = v
            self.on_change(v)

    def nudge(self, delta: float) -> None:
        self.set(round(self.value + delta, 3))
        if self.on_release:
            self.on_release()

    def handle_event(self, event: pygame.event.Event) -> bool:
        grab = self.rect.inflate(24, 30)
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1 and grab.collidepoint(event.pos):
            self.dragging = True
            self._set_from_x(event.pos[0])
            return True
        if event.type == pygame.MOUSEMOTION and self.dragging:
            self._set_from_x(event.pos[0])
            return True
        if event.type == pygame.MOUSEBUTTONUP and event.button == 1 and self.dragging:
            self.dragging = False
            if self.on_release:
                self.on_release()
            return True
        return False

    def draw(self, surf: pygame.Surface) -> None:
        r = self.rect
        track = pygame.Rect(r.x, r.centery - 5, r.w, 10)
        pygame.draw.rect(surf, (10, 18, 44), track, border_radius=5)
        fill = pygame.Rect(track.x, track.y, int(track.w * self.value), track.h)
        if fill.w > 0:
            pygame.draw.rect(surf, C.BLUE, fill, border_radius=5)
            pygame.draw.rect(surf, C.CYAN, fill.inflate(0, -6), border_radius=3)
        pygame.draw.rect(surf, (34, 88, 210), track, 2, border_radius=5)
        kx = r.x + int(r.w * self.value)
        pygame.draw.circle(surf, (6, 12, 34), (kx, r.centery), 15)
        pygame.draw.circle(surf, C.CYAN if (self.dragging or self.focused) else C.ICE, (kx, r.centery), 12)
        pygame.draw.circle(surf, C.BLUE, (kx, r.centery), 12, 3)
        draw_text(surf, f"{int(round(self.value * 100))}%", 26, C.ICE, (r.right + 26, r.centery), "midleft")
