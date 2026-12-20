"""Audio manager: music tracks, sound effects, volume settings.

Music and sound effects are synthesised by `synth.py`, so the game needs no audio
files. To use your own music, drop `menu.ogg`, `game.ogg` or `boss.ogg` (also .wav
or .mp3) into `assets/music/` - they override the built-in tracks.
"""
from __future__ import annotations

import sys
import threading
from pathlib import Path

import pygame

from . import synth

ASSET_DIR = Path(__file__).resolve().parent.parent / "assets" / "music"
CUSTOM_EXT = (".ogg", ".wav", ".mp3")


def music_dirs() -> list[Path]:
    """Folders searched for custom music (the game folder, the working dir, and next to a built exe)."""
    dirs = [ASSET_DIR, Path.cwd() / "assets" / "music"]
    if getattr(sys, "frozen", False):
        dirs.insert(0, Path(sys.executable).resolve().parent / "assets" / "music")
    return dirs


class Audio:
    def __init__(self, settings: dict) -> None:
        self.settings = settings
        self.enabled = False
        self.current: str | None = None
        self._channel: pygame.mixer.Channel | None = None
        self._sfx: dict[str, pygame.mixer.Sound] = {}
        self._tracks: dict[str, pygame.mixer.Sound] = {}
        self._track_arrays: dict[str, object] = {}
        self._lock = threading.Lock()
        self._thread: threading.Thread | None = None
        try:
            pygame.mixer.pre_init(synth.SR, -16, 2, 512)
            if not pygame.mixer.get_init():
                pygame.mixer.init(synth.SR, -16, 2, 512, allowedchanges=0)
            pygame.mixer.set_num_channels(24)
            pygame.mixer.set_reserved(1)
            self._channel = pygame.mixer.Channel(0)
            self.enabled = True
        except (pygame.error, TypeError):
            self.enabled = False

    # ------------------------------------------------------------ loading
    def preload(self) -> None:
        """Build sound effects now and the other music tracks in a background thread."""
        if not self.enabled:
            return
        for name, arr in synth.make_sfx().items():
            self._sfx[name] = pygame.sndarray.make_sound(arr)

        def work() -> None:
            for name in synth.TRACKS:
                if name not in self._track_arrays:
                    arr = synth.make_track(name)
                    with self._lock:
                        self._track_arrays[name] = arr

        self._thread = threading.Thread(target=work, daemon=True)
        self._thread.start()

    def _track(self, name: str) -> pygame.mixer.Sound:
        if name not in self._tracks:
            with self._lock:
                arr = self._track_arrays.get(name)
            if arr is None:
                arr = synth.make_track(name)
                with self._lock:
                    self._track_arrays[name] = arr
            self._tracks[name] = pygame.sndarray.make_sound(arr)
        return self._tracks[name]

    @staticmethod
    def _custom_file(name: str) -> Path | None:
        for folder in music_dirs():
            for ext in CUSTOM_EXT:
                p = folder / f"{name}{ext}"
                if p.exists():
                    return p
        return None

    # ------------------------------------------------------------ music
    def _music_volume(self) -> float:
        return 0.0 if self.settings.get("mute") else float(self.settings.get("music_volume", 0.6))

    def _sfx_volume(self) -> float:
        return 0.0 if self.settings.get("mute") else float(self.settings.get("sfx_volume", 0.8))

    def play_music(self, name: str) -> None:
        if not self.enabled or name == self.current:
            return
        self.current = name
        custom = self._custom_file(name)
        try:
            if custom is not None:
                self._channel.stop()
                pygame.mixer.music.load(str(custom))
                pygame.mixer.music.play(-1, fade_ms=600)
            else:
                pygame.mixer.music.stop()
                self._channel.play(self._track(name), loops=-1, fade_ms=600)
        except pygame.error:
            return
        self.apply_volumes()

    def stop_music(self, fade_ms: int = 400) -> None:
        if not self.enabled:
            return
        self.current = None
        self._channel.fadeout(fade_ms)
        pygame.mixer.music.fadeout(fade_ms)

    def apply_volumes(self) -> None:
        if not self.enabled:
            return
        vol = self._music_volume()
        self._channel.set_volume(vol)
        pygame.mixer.music.set_volume(vol)

    # ------------------------------------------------------------ effects
    def sfx(self, name: str, volume: float = 1.0) -> None:
        if not self.enabled:
            return
        snd = self._sfx.get(name)
        if snd is None:
            return
        vol = self._sfx_volume() * volume
        if vol <= 0:
            return
        snd.set_volume(min(1.0, vol))
        snd.play()
