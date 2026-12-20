"""Story pages (typewriter text) and the chapter list."""
from __future__ import annotations

from collections.abc import Callable

import pygame

from .. import constants as C
from ..story import CHAPTERS, Page
from ..ui import Button, draw_text, wrap_text
from .base import MenuLikeScene


class StoryScene(MenuLikeScene):
    CPS = 55  # characters per second

    def __init__(self, app, pages: list[Page], on_done: Callable[[], None]) -> None:
        super().__init__(app, seed=4)
        self.pages = pages
        self.on_done = on_done
        self.idx = 0
        self.chars = 0.0
        self.finished = False

    def on_enter(self) -> None:
        self.app.audio.play_music("menu")

    def _body_lines(self) -> list[str]:
        return wrap_text(self.pages[self.idx][1], 34, 780)

    def _total_chars(self) -> int:
        return sum(len(s) for s in self._body_lines())

    def advance(self) -> None:
        if self.chars < self._total_chars():
            self.chars = self._total_chars()
            return
        self.app.audio.sfx("click")
        if self.idx + 1 < len(self.pages):
            self.idx += 1
            self.chars = 0.0
        else:
            self.finish()

    def finish(self) -> None:
        if not self.finished:
            self.finished = True
            self.on_done()

    def handle_event(self, event: pygame.event.Event) -> None:
        if event.type == pygame.KEYDOWN:
            if event.key in (pygame.K_SPACE, pygame.K_RETURN, pygame.K_KP_ENTER):
                self.advance()
            elif event.key == pygame.K_ESCAPE:
                self.finish()
        elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            self.advance()

    def update(self, dt: float) -> None:
        super().update(dt)
        self.chars += self.CPS * dt

    def draw(self, surf: pygame.Surface) -> None:
        self.draw_backdrop(surf)
        title, _ = self.pages[self.idx]
        draw_text(surf, title, 72, C.CYAN, (C.WIDTH // 2, 150))
        pygame.draw.line(surf, (30, 80, 200), (C.WIDTH // 2 - 200, 200), (C.WIDTH // 2 + 200, 200), 2)

        remaining = int(self.chars)
        y = 250
        for line in self._body_lines():
            shown = line[:max(0, remaining)]
            remaining -= len(line)
            if shown:
                draw_text(surf, shown, 34, C.ICE, (C.WIDTH // 2, y))
            y += 44

        done = self.chars >= self._total_chars()
        hint = "SPACE / click to continue" if done else "SPACE to skip the text"
        if not done or int(self.time * 2) % 2 == 0:
            draw_text(surf, hint, 24, (90, 130, 210), (C.WIDTH // 2, C.HEIGHT - 70))
        draw_text(surf, f"{self.idx + 1} / {len(self.pages)}   -   ESC skips", 20, (70, 95, 150),
                  (C.WIDTH // 2, C.HEIGHT - 36))


class ChapterSelectScene(MenuLikeScene):
    """Replay any unlocked chapter."""

    def __init__(self, app) -> None:
        super().__init__(app, seed=5)
        best = app.save.data["best_level"]
        self.buttons: list[Button] = []
        w, h = 620, 62
        x = C.WIDTH // 2 - w // 2
        for i, ch in enumerate(CHAPTERS):
            unlocked = best >= ch.unlock_level or ch.key in app.save.data["story_seen"]
            label = ch.name if unlocked else f"LOCKED  -  reach level {ch.unlock_level}"
            self.buttons.append(Button((x, 150 + i * 80, w, h), label, (lambda c=ch: self.open(c)), size=32,
                                       enabled=unlocked))
        self.back = Button((C.WIDTH // 2 - 110, 620, 220, 50), "BACK", self.go_back, size=32)
        self.focus = 0

    def on_enter(self) -> None:
        self.app.audio.play_music("menu")

    def open(self, chapter) -> None:
        self.app.audio.sfx("click")
        self.app.save.mark_story_seen(chapter.key)
        self.app.save.save()
        self.app.change_scene(StoryScene(self.app, chapter.pages, lambda: self.app.change_scene(ChapterSelectScene(self.app))))

    def go_back(self) -> None:
        self.app.audio.sfx("back")
        from .menu import MenuScene
        self.app.change_scene(MenuScene(self.app))

    def handle_event(self, event: pygame.event.Event) -> None:
        if event.type == pygame.KEYDOWN:
            items = self.buttons + [self.back]
            if event.key == pygame.K_ESCAPE:
                self.go_back()
            elif event.key in (pygame.K_DOWN, pygame.K_s):
                self.focus = (self.focus + 1) % len(items)
            elif event.key in (pygame.K_UP, pygame.K_w):
                self.focus = (self.focus - 1) % len(items)
            elif event.key in (pygame.K_RETURN, pygame.K_SPACE):
                items[self.focus].click()
            for i, b in enumerate(items):
                b.focused = i == self.focus
            return
        for b in self.buttons + [self.back]:
            if b.handle_event(event):
                return

    def update(self, dt: float) -> None:
        super().update(dt)
        mouse = pygame.mouse.get_pos()
        items = self.buttons + [self.back]
        for i, b in enumerate(items):
            b.focused = i == self.focus
            b.update(dt, mouse)

    def draw(self, surf: pygame.Surface) -> None:
        self.draw_backdrop(surf)
        draw_text(surf, "STORY", 70, C.CYAN, (C.WIDTH // 2, 70))
        draw_text(surf, "Replay the chapters you have unlocked by beating bosses.", 24, (110, 150, 220),
                  (C.WIDTH // 2, 112))
        for b in self.buttons + [self.back]:
            b.draw(surf)
