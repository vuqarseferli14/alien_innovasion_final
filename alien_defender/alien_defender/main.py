"""Alien Defender - run this file to play:  python main.py

Options:
  --selftest   run the game headless for a few seconds and exit (used by CI / release builds)
"""
from __future__ import annotations

import os
import sys
import tempfile


def selftest() -> int:
    os.environ["SDL_VIDEODRIVER"] = "dummy"
    os.environ["SDL_AUDIODRIVER"] = "dummy"
    os.environ["ALIEN_DEFENDER_SAVE_DIR"] = tempfile.mkdtemp(prefix="alien_defender_selftest_")
    import pygame

    from game.app import App
    from game.scenes.play import InputFrame, PlayScene

    app = App()
    for _ in range(30):
        app.frame(1 / 60, [])
    play = PlayScene(app, 1)
    play.input_fn = lambda: InputFrame(pygame.Vector2(0.4, -0.2), True, False)
    app.scene = play
    for _ in range(240):
        app.frame(1 / 60, [])
    boss = PlayScene(app, 5)
    app.scene = boss
    for _ in range(240):
        app.frame(1 / 60, [])
    pygame.quit()
    print("selftest ok")
    return 0


def main() -> None:
    if "--selftest" in sys.argv:
        raise SystemExit(selftest())
    from game.app import App

    App().run()


if __name__ == "__main__":
    main()
