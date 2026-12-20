# Alien Defender — Project Plan

A Python / pygame space shooter. This plan was written **before** the code, and the
game in this repo follows it. Tick items off in `docs/TODO.md`.

## 1. Goals (your wish list → how it is solved)

| Wish | Solution |
|---|---|
| Ship moves, shoots aliens, **max 3 shots** | Base Pulse Cannon keeps the original rule: 3 shots in flight. An ammo pips HUD shows what is left. |
| **Main menu** in **blue + black** | `scenes/menu.py` — black→navy gradient, neon-blue buttons, glowing title, animated ship + helpers preview. |
| **Coin system** | Aliens drop coins, coins are magnet-collected, saved to disk, spent in the Hangar. |
| **Level system, boss every 5 levels** | `levels.py` builds each wave; levels 5/10/15/20… spawn a boss (4 designs, 3 phases each, scaling HP). |
| **Mini helper rockets, upgradable in the main menu** | 3 helper types (Gunner, Missile, Guard Drone) — buy up to 3 of each, upgrade level 1→5 in the Hangar. |
| **Different main rockets** with different ammo + helper slots | 4 ships: Starling (pulse), Viper (scatter), Titan (piercing plasma), Specter (homing missiles). |
| **Buff bubbles** from killed aliens | 9 buffs: shield, rapid fire, power, triple shot, ammo+, magnet, helper drive, repair, nova. |
| **Better movement** (not only left/right) | 8-direction movement with acceleration, free forward/backward roaming, tilt, dash (Shift). |
| **Little story** | Intro + 4 chapters unlocked by bosses; replayable from the menu (`story.py`). |
| **Sound & music settings** | Settings screen: music volume, SFX volume, mute, shake, fullscreen, FPS, reset progress. |
| **Music in the game** | Built-in procedural synth music (menu / game / boss) + SFX. Drop your own `.ogg` in `assets/music/` to override. |
| **GitHub workflow + to-do list** | `.github/workflows/` (CI, release build, to-do → issues) and `docs/TODO.md`. |

## 2. Architecture

```
main.py                 entry point
game/
  constants.py          window size, colour palette (blue/black)
  data.py               ships, ammo, helpers, upgrades, buffs, aliens, bosses
  save.py               JSON save file (coins, upgrades, settings, progress)
  shop.py               buy / equip / upgrade rules (pure functions, unit-tested)
  synth.py              numpy synthesiser → music + sound effects
  audio.py              mixer wrapper (volumes, music switching, custom files)
  graphics.py           procedural sprites, starfield, glow helpers
  ui.py                 Button, Slider, text helpers
  story.py              chapters / pages
  levels.py             wave + boss configuration per level
  app.py                window, main loop, scene switching, fade
  entities/             player, helpers, projectiles, enemies, boss, pickups, effects
  scenes/               menu, hangar, settings, story, play
tests/                  headless smoke + rules tests (pytest)
.github/                CI, release build, to-do → issues
```

Rules of thumb: scenes never talk to pygame input directly in `update` (play scene reads one
`InputFrame`, so tests can inject input); all balance numbers live in `data.py`/`levels.py`.

## 3. Milestones

1. **Core** — window, scenes, save file, input, player movement.
2. **Combat** — bullets, alien waves, collisions, HP, score.
3. **Economy** — coins, Hangar (ships / helpers / upgrades), shop rules.
4. **Content** — bosses, buffs, story, levels 1–20 + endless.
5. **Polish** — music, SFX, settings, screen shake, particles, HUD.
6. **Delivery** — tests, CI, release builds, README, to-do list.

## 4. Balance cheat-sheet

- Coins per kill: drone 1 · shooter 2 · tank 4 · boss 40+ · level clear bonus `10 + 2×level` (×5 on boss levels).
- Bubble chance: 12–30 % per kill, boss always drops 3.
- Upgrade cost grows ~+90 % of base per level; ships cost 400 / 900 / 1600.
- Player gets +1 HP at the start of every level (up to max) and full heal after a boss.

## 5. Out of scope (ideas for later)

Gamepad support, online leaderboard, more ships/bosses, level select, custom key bindings.
These are tracked in `docs/TODO.md` under *Backlog*.
