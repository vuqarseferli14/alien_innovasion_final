# Alien Defender - To-Do List

Tick boxes by editing this file on GitHub (pencil icon -> change `[ ]` to `[x]` -> commit).
The **Backlog** section can be turned into real GitHub issues: Actions tab -> "To-do list to issues" -> Run workflow.

---

## 1. Your GitHub to-do (do these in order)

- [ ] Create a GitHub account / sign in, then make a **new empty repository** named `alien-defender` (no README, no .gitignore - the project already has them)
- [ ] Install Git on your PC and run the commands in `docs/GITHUB_SETUP.md` to push the project
- [ ] Open the repo's **Actions** tab and check that **CI** turned green (tests + lint on Python 3.10 / 3.12 / 3.13)
- [ ] In **Settings -> Actions -> General -> Workflow permissions** choose *Read and write permissions* (needed for releases and issues)
- [ ] Play the game yourself: `pip install -r requirements.txt` then `python main.py`
- [ ] Tick off anything in the Backlog you want, or run **To-do list to issues** (dry run first) to get them as issues
- [ ] When you are happy: `git tag v1.0.0` and `git push origin v1.0.0` -> the **Release build** workflow makes Windows / macOS / Linux downloads
- [ ] (Optional) Settings -> Branches -> add a rule for `main`: require the **CI** check before merging
- [ ] (Optional) Add a screenshot of the menu to the README
- [ ] (Optional) Pick a license (Settings -> "Add license") if you will share the code

---

## 2. Done (built in version 1.0.0)

- [x] Plan written first (`PLAN.md`)
- [x] Main menu in **blue and black** (Play / Hangar / Story / Settings / Quit)
- [x] Settings: music volume, sound volume, mute, screen shake, fullscreen, FPS counter, reset progress
- [x] Music + sound effects (menu, game and boss tracks, generated in code; your own .ogg files can override)
- [x] Better movement: 8 directions (forward / backward / sideways), smooth acceleration, tilt, **dash** (Shift)
- [x] Original rule kept: the starter ship's Pulse Cannon allows **3 shots in flight**
- [x] **Coin system**: aliens drop coins, level-clear bonus, saved between sessions
- [x] **Level system**: waves get bigger / faster / meaner; **boss every 5 levels** (4 bosses, 3 phases each)
- [x] **Mini helper rockets** (Gunner, Missile, Guard Drone): buy up to 3 of each and upgrade to level 5 in the Hangar
- [x] **4 main rockets** with different ammo and helper slots (Starling, Viper, Titan, Specter)
- [x] **Buff bubbles** dropped by aliens: shield, rapid fire, power, triple shot, ammo+, magnet, helper drive, repair, nova
- [x] Ship upgrades in the Hangar (hull, engines, cannon, clip, coin magnet)
- [x] **Story**: intro + 4 chapters unlocked by bosses, replayable from the menu
- [x] Pause menu, game-over screen, save file (JSON), corrupt-save recovery
- [x] Automated tests + lint, GitHub CI, release builds, issue / PR templates

---

## 3. Backlog (ideas for later)

### gameplay
- [ ] Gamepad / controller support
- [ ] Rebindable keys in Settings
- [ ] Level select screen for levels you already beat
- [ ] Difficulty setting (Easy / Normal / Hard)
- [ ] Daily challenge level with a fixed random seed

### content
- [ ] Two more main rockets (e.g. laser beam ship, drone-carrier ship)
- [ ] A fourth helper type (healing drone)
- [ ] Mini-boss every 3rd level
- [ ] New alien types that split or teleport
- [ ] Achievements screen (first boss, 1000 coins, no-hit level...)

### polish
- [ ] Real artwork pack (replace the generated sprites) with the same names
- [ ] Animated boss death and a proper end-credits scene after level 20
- [ ] Voice-over or text-to-speech for story pages
- [ ] Controller / touch-friendly menu navigation

### tech
- [ ] Add a screenshot test (golden images) for the menu and hangar
- [ ] Publish to itch.io from the release workflow
- [ ] Web build with pygbag
- [ ] Online high-score table
