"""Settings: sound, music and display options."""
from __future__ import annotations

import pygame

from .. import constants as C
from ..ui import Button, Slider, draw_text, panel
from .base import MenuLikeScene


class SettingsScene(MenuLikeScene):
    def __init__(self, app) -> None:
        super().__init__(app, seed=3)
        self.s = app.save.settings
        self.audio = app.audio
        self.reset_armed = 0.0
        self.focus = 0

        x_ctl, w_ctl = 520, 240
        ys = [190 + i * 62 for i in range(7)]
        self.labels = ["Music volume", "Sound effects", "Mute all audio", "Screen shake",
                       "Fullscreen (F11)", "Show FPS", "Progress"]

        self.music = Slider((x_ctl, ys[0] - 10, w_ctl, 20), self.s["music_volume"], self._music_changed)
        self.sfx = Slider((x_ctl, ys[1] - 10, w_ctl, 20), self.s["sfx_volume"], self._sfx_changed,
                          on_release=lambda: self.audio.sfx("shoot"))
        self.mute = Button((x_ctl, ys[2] - 22, w_ctl, 44), "", lambda: self._toggle("mute"), size=28)
        self.shake = Button((x_ctl, ys[3] - 22, w_ctl, 44), "", lambda: self._toggle("shake"), size=28)
        self.full = Button((x_ctl, ys[4] - 22, w_ctl, 44), "", self._toggle_fullscreen, size=28)
        self.fps = Button((x_ctl, ys[5] - 22, w_ctl, 44), "", lambda: self._toggle("show_fps"), size=28)
        self.reset = Button((x_ctl, ys[6] - 22, w_ctl, 44), "RESET PROGRESS", self._reset, size=26, danger=True)
        self.back = Button((C.WIDTH // 2 - 110, 640, 220, 50), "BACK", self.go_back, size=32)
        self.ys = ys
        self.items = [self.music, self.sfx, self.mute, self.shake, self.full, self.fps, self.reset, self.back]
        self._refresh()

    def on_enter(self) -> None:
        self.audio.play_music("menu")

    # ------------------------------------------------------------ logic
    def _refresh(self) -> None:
        def onoff(v: bool) -> str:
            return "ON" if v else "OFF"
        self.mute.text = onoff(self.s["mute"])
        self.shake.text = onoff(self.s["shake"])
        self.full.text = onoff(self.s["fullscreen"])
        self.fps.text = onoff(self.s["show_fps"])
        self.reset.text = "CLICK AGAIN TO CONFIRM" if self.reset_armed > 0 else "RESET PROGRESS"
        for i, it in enumerate(self.items):
            it.focused = i == self.focus

    def _music_changed(self, v: float) -> None:
        self.s["music_volume"] = round(v, 3)
        self.audio.apply_volumes()

    def _sfx_changed(self, v: float) -> None:
        self.s["sfx_volume"] = round(v, 3)

    def _toggle(self, key: str) -> None:
        self.s[key] = not self.s[key]
        self.audio.apply_volumes()
        self.audio.sfx("click")
        self._refresh()

    def _toggle_fullscreen(self) -> None:
        self.app.set_fullscreen(not self.app.fullscreen)
        self.audio.sfx("click")
        self._refresh()

    def _reset(self) -> None:
        if self.reset_armed > 0:
            self.app.save.reset_progress()
            self.reset_armed = 0.0
            self.audio.sfx("buy")
        else:
            self.reset_armed = 3.0
            self.audio.sfx("error")
        self._refresh()

    def go_back(self) -> None:
        self.audio.sfx("back")
        self.app.save.save()
        from .menu import MenuScene
        self.app.change_scene(MenuScene(self.app))

    # ------------------------------------------------------------ events
    def handle_event(self, event: pygame.event.Event) -> None:
        if event.type == pygame.KEYDOWN:
            k = event.key
            if k == pygame.K_ESCAPE:
                self.go_back()
            elif k in (pygame.K_DOWN, pygame.K_s):
                self.focus = (self.focus + 1) % len(self.items)
            elif k in (pygame.K_UP, pygame.K_w):
                self.focus = (self.focus - 1) % len(self.items)
            elif k in (pygame.K_LEFT, pygame.K_RIGHT):
                it = self.items[self.focus]
                if isinstance(it, Slider):
                    it.nudge(0.05 if k == pygame.K_RIGHT else -0.05)
            elif k in (pygame.K_RETURN, pygame.K_SPACE):
                it = self.items[self.focus]
                if isinstance(it, Button):
                    it.click()
            self._refresh()
            return
        for it in self.items:
            if isinstance(it, Slider):
                if it.handle_event(event):
                    return
            elif it.handle_event(event):
                self._refresh()
                return

    def update(self, dt: float) -> None:
        super().update(dt)
        if self.reset_armed > 0:
            self.reset_armed = max(0.0, self.reset_armed - dt)
            if self.reset_armed == 0:
                self._refresh()
        mouse = pygame.mouse.get_pos()
        for it in self.items:
            if isinstance(it, Button):
                it.update(dt, mouse)

    def draw(self, surf: pygame.Surface) -> None:
        self.draw_backdrop(surf)
        draw_text(surf, "SETTINGS", 70, C.CYAN, (C.WIDTH // 2, 70))
        panel(surf, (170, 126, 620, 484), (6, 12, 34), (28, 70, 170), 2, 14, alpha=200)
        for label, y in zip(self.labels, self.ys):
            draw_text(surf, label, 30, C.ICE, (210, y), "midleft", shadow=None)
        for it in self.items:
            it.draw(surf)
        if not self.audio.enabled:
            draw_text(surf, "No audio device found - sound is unavailable.", 22, C.ORANGE, (C.WIDTH // 2, 614))
