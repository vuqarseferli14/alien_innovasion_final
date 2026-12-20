# Custom music (optional)

The game makes all of its music and sound effects in code, so this folder can stay empty.

To use your own tracks, drop files here named exactly:

| File | Plays in |
|---|---|
| `menu.ogg` | Main menu, hangar, settings, story |
| `game.ogg` | Normal levels |
| `boss.ogg` | Boss levels (every 5th level) |

`.ogg`, `.wav` and `.mp3` all work. Your file replaces the built-in track and loops forever.
Only use music you have the right to use (your own, or free / licensed tracks).

For the built Windows / Linux version, put the files in `assets/music/` **next to the game executable** (the folder is already in the download).
On macOS, custom music is easiest when running from source (`python main.py`).
