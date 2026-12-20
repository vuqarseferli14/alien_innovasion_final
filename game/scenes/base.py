"""Scene base class."""
from __future__ import annotations

import pygame

from .. import constants as C
from ..graphics import Starfield, make_background
from ..ui import draw_text


class Scene:
    def __init__(self, app) -> None:
        self.app = app

    def on_enter(self) -> None:  # called when the scene becomes active
        pass

    def handle_event(self, event: pygame.event.Event) -> None:
        pass

    def update(self, dt: float) -> None:
        pass

    def draw(self, surf: pygame.Surface) -> None:
        pass


class MenuLikeScene(Scene):
    """Shared blue/black backdrop with drifting stars and a coin counter."""

    def __init__(self, app, seed: int = 1) -> None:
        super().__init__(app)
        self.stars = Starfield(seed=seed, n=130)
        self.time = 0.0

    def update(self, dt: float) -> None:
        self.time += dt
        self.stars.update(dt)

    def draw_backdrop(self, surf: pygame.Surface) -> None:
        surf.blit(make_background(), (0, 0))
        self.stars.draw(surf)

    def draw_coins(self, surf: pygame.Surface, pos=(C.WIDTH - 30, 34)) -> None:
        from ..graphics import coin_frames
        coin = coin_frames(12)[0]
        text = f"{self.app.save.coins}"
        rect = draw_text(surf, text, 40, C.GOLD, pos, "midright")
        surf.blit(coin, coin.get_rect(midright=(rect.left - 8, rect.centery)))
