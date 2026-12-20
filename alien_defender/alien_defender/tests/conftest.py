import os
import sys
import tempfile
from pathlib import Path

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
os.environ["ALIEN_DEFENDER_SAVE_DIR"] = tempfile.mkdtemp(prefix="alien_defender_test_")
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import pytest  # noqa: E402


@pytest.fixture(scope="session")
def app():
    from game.app import App
    a = App()
    yield a
    import pygame
    pygame.quit()


@pytest.fixture()
def save(tmp_path):
    from game.save import SaveData
    sd = SaveData(tmp_path / "save.json")
    sd.load()
    return sd
