"""Application: window, main loop, scene switching with a fade."""
from __future__ import annotations

import pygame

from . import constants as C
from .audio import Audio
from .save import SaveData
from .ui import draw_text

FADE_TIME = 0.16


class App:
    def __init__(self) -> None:
        pygame.init()
        pygame.display.set_caption(C.TITLE)
        try:
            self.screen = pygame.display.set_mode((C.WIDTH, C.HEIGHT), pygame.SCALED | pygame.RESIZABLE)
        except pygame.error:
            self.screen = pygame.display.set_mode((C.WIDTH, C.HEIGHT))
        self.clock = pygame.time.Clock()
        self.save = SaveData()
        self.save.load()
        self.audio = Audio(self.save.settings)
        self.audio.preload()
        self.audio.apply_volumes()
        self.running = True
        self.scene = None
        self._pending = None
        self.fade = 0.0
        self.fullscreen = False
        if self.save.settings.get("fullscreen"):
            self.set_fullscreen(True)

        from .scenes.menu import MenuScene
        self.scene = MenuScene(self)
        self.scene.on_enter()

    # ---------------------------------------------------------------- scenes
    def change_scene(self, scene, instant: bool = False) -> None:
        if instant:
            self.scene = scene
            scene.on_enter()
            self._pending = None
        else:
            self._pending = scene

    def set_fullscreen(self, on: bool) -> None:
        if on != self.fullscreen:
            try:
                pygame.display.toggle_fullscreen()
            except pygame.error:
                return
            self.fullscreen = on
        self.save.settings["fullscreen"] = self.fullscreen

    # ---------------------------------------------------------------- loop
    def frame(self, dt: float, events: list[pygame.event.Event]) -> None:
        """One update + draw. Separate from run() so tests can drive it."""
        for e in events:
            if e.type == pygame.QUIT:
                self.running = False
            elif e.type == pygame.KEYDOWN and e.key == pygame.K_F11:
                self.set_fullscreen(not self.fullscreen)
            elif self._pending is None:
                self.scene.handle_event(e)

        if self._pending is not None:
            self.fade = min(1.0, self.fade + dt / FADE_TIME)
            if self.fade >= 1.0:
                self.scene = self._pending
                self._pending = None
                self.scene.on_enter()
        elif self.fade > 0:
            self.fade = max(0.0, self.fade - dt / FADE_TIME)

        self.scene.update(dt)
        self.scene.draw(self.screen)
        if self.save.settings.get("show_fps"):
            draw_text(self.screen, f"{self.clock.get_fps():.0f} FPS", 20, C.GREY, (C.WIDTH - 8, C.HEIGHT - 6), "bottomright")
        if self.fade > 0:
            veil = pygame.Surface((C.WIDTH, C.HEIGHT))
            veil.set_alpha(int(255 * self.fade))
            self.screen.blit(veil, (0, 0))

    def run(self) -> None:
        while self.running:
            dt = min(self.clock.tick(C.FPS) / 1000.0, 0.05)
            self.frame(dt, pygame.event.get())
            pygame.display.flip()
        self.quit()

    def quit(self) -> None:
        self.save.save()
        pygame.quit()
