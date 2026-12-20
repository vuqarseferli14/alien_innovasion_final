"""Main menu - blue and black."""
from __future__ import annotations

import math

import pygame

from .. import constants as C
from .. import shop
from ..data import SHIPS
from ..graphics import add_glow, helper_sprite, ship_sprite
from ..ui import Button, draw_glow_text, draw_text, panel
from .base import MenuLikeScene


class MenuScene(MenuLikeScene):
    def __init__(self, app) -> None:
        super().__init__(app, seed=1)
        self.buttons: list[Button] = []
        self.focus = 0
        self._build()

    def on_enter(self) -> None:
        self.app.audio.play_music("menu")
        self._build()

    # ------------------------------------------------------------ layout
    def _build(self) -> None:
        lvl = self.app.save.level
        labels = [
            (f"PLAY  -  LEVEL {lvl}" if lvl > 1 else "PLAY", self.play),
            ("HANGAR", self.hangar),
            ("STORY", self.story),
            ("SETTINGS", self.settings),
            ("QUIT", self.quit),
        ]
        w, h, gap = 340, 56, 14
        x = C.WIDTH // 2 - w // 2
        y0 = 296
        self.buttons = [Button((x, y0 + i * (h + gap), w, h), text, fn, size=36) for i, (text, fn) in enumerate(labels)]
        self.focus = min(self.focus, len(self.buttons) - 1)
        self._sync_focus()

    def _sync_focus(self) -> None:
        for i, b in enumerate(self.buttons):
            b.focused = i == self.focus

    # ------------------------------------------------------------ actions
    def _click_sfx(self) -> None:
        self.app.audio.sfx("click")

    def play(self) -> None:
        self._click_sfx()
        from ..story import chapter_by_key
        from .play import PlayScene
        from .story_scene import StoryScene
        save = self.app.save
        if "intro" not in save.data["story_seen"]:
            save.mark_story_seen("intro")
            save.save()
            pages = chapter_by_key("intro").pages
            self.app.change_scene(StoryScene(self.app, pages, lambda: self.app.change_scene(PlayScene(self.app))))
        else:
            self.app.change_scene(PlayScene(self.app))

    def hangar(self) -> None:
        self._click_sfx()
        from .hangar import HangarScene
        self.app.change_scene(HangarScene(self.app))

    def story(self) -> None:
        self._click_sfx()
        from .story_scene import ChapterSelectScene
        self.app.change_scene(ChapterSelectScene(self.app))

    def settings(self) -> None:
        self._click_sfx()
        from .settings import SettingsScene
        self.app.change_scene(SettingsScene(self.app))

    def quit(self) -> None:
        self.app.running = False

    # ------------------------------------------------------------ events
    def handle_event(self, event: pygame.event.Event) -> None:
        if event.type == pygame.KEYDOWN:
            if event.key in (pygame.K_DOWN, pygame.K_s):
                self.focus = (self.focus + 1) % len(self.buttons)
                self.app.audio.sfx("hover")
            elif event.key in (pygame.K_UP, pygame.K_w):
                self.focus = (self.focus - 1) % len(self.buttons)
                self.app.audio.sfx("hover")
            elif event.key in (pygame.K_RETURN, pygame.K_SPACE, pygame.K_KP_ENTER):
                self.buttons[self.focus].click()
            elif event.key == pygame.K_ESCAPE:
                self.quit()
            self._sync_focus()
        elif event.type == pygame.MOUSEMOTION:
            for i, b in enumerate(self.buttons):
                if b.rect.collidepoint(event.pos) and i != self.focus:
                    self.focus = i
                    self.app.audio.sfx("hover")
                    self._sync_focus()
        else:
            for b in self.buttons:
                if b.handle_event(event):
                    break

    def update(self, dt: float) -> None:
        super().update(dt)
        mouse = pygame.mouse.get_pos()
        for b in self.buttons:
            b.update(dt, mouse)

    # ------------------------------------------------------------ draw
    def draw(self, surf: pygame.Surface) -> None:
        self.draw_backdrop(surf)
        t = self.time

        # title
        draw_glow_text(surf, "ALIEN", 120, C.ICE, C.BLUE, (C.WIDTH // 2, 92))
        draw_glow_text(surf, "DEFENDER", 120, C.CYAN, C.BLUE, (C.WIDTH // 2, 178))
        draw_text(surf, "DEFEND EARTH  -  UPGRADE  -  SURVIVE", 26, (110, 160, 235), (C.WIDTH // 2, 248))
        pygame.draw.line(surf, (30, 80, 200), (C.WIDTH // 2 - 160, 268), (C.WIDTH // 2 + 160, 268), 2)

        for b in self.buttons:
            b.draw(surf)

        self._draw_status(surf)
        self._draw_ship_preview(surf, t)
        self.draw_coins(surf)
        draw_text(surf, f"v{C.VERSION}   -   F11 fullscreen   -   Arrows/Enter or mouse", 20, (70, 95, 150),
                  (C.WIDTH // 2, C.HEIGHT - 18))

    def _draw_status(self, surf: pygame.Surface) -> None:
        save = self.app.save
        rect = pygame.Rect(36, 330, 236, 190)
        panel(surf, rect, (6, 12, 34), (28, 70, 170), 2, 12, alpha=200)
        draw_text(surf, "COMMANDER", 26, C.CYAN, (rect.centerx, rect.y + 24))
        rows = [("Level", str(save.level)), ("Best level", str(save.data["best_level"])),
                ("Best score", str(save.data["best_score"])), ("Aliens downed", str(save.data["stats"]["kills"])),
                ("Bosses", str(save.data["stats"]["bosses"]))]
        for i, (k, v) in enumerate(rows):
            y = rect.y + 56 + i * 25
            draw_text(surf, k, 22, (120, 150, 210), (rect.x + 16, y), "midleft", shadow=None)
            draw_text(surf, v, 24, C.ICE, (rect.right - 16, y), "midright", shadow=None)

    def _draw_ship_preview(self, surf: pygame.Surface, t: float) -> None:
        save = self.app.save
        ship = SHIPS[save.data["selected_ship"]]
        cx, cy = 810, 420 + math.sin(t * 1.6) * 8
        add_glow(surf, (cx, cy), 150, (20, 70, 200), 0.55)
        sprite = pygame.transform.rotozoom(ship_sprite(ship.key, 64), math.sin(t * 0.8) * 4, 2.2)
        surf.blit(sprite, sprite.get_rect(center=(cx, cy)))
        # engine flame
        fl = 30 + 10 * math.sin(t * 30)
        pygame.draw.polygon(surf, (40, 130, 255), [(cx - 12, cy + 64), (cx + 12, cy + 64), (cx, cy + 64 + fl)])
        pygame.draw.polygon(surf, (200, 240, 255), [(cx - 6, cy + 64), (cx + 6, cy + 64), (cx, cy + 64 + fl * 0.6)])
        lo = shop.loadout(save)
        for i, (key, _lvl) in enumerate(lo):
            a = t * 1.9 + math.tau * i / max(1, len(lo))
            img = helper_sprite(key, 30)
            p = (cx + math.cos(a) * 118, cy + 10 + math.sin(a) * 46)
            surf.blit(img, img.get_rect(center=p))
        draw_text(surf, ship.name.upper(), 34, C.CYAN, (cx, 548))
        draw_text(surf, f"{len(lo)} helper rocket{'s' if len(lo) != 1 else ''} equipped", 22, (120, 160, 230), (cx, 576))
