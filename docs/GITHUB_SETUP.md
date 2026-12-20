# GitHub setup (step by step)

## 1. Create the repository
1. On github.com click **New repository**. Name it `alien-defender`. Leave *Add a README* **unticked**. Click **Create**.
2. Copy the repository URL it shows (`https://github.com/<you>/alien-defender.git`).

## 2. Push the project (run inside the `alien_defender` folder)
```bash
git init -b main
git add .
git commit -m "Alien Defender 1.0.0"
git remote add origin https://github.com/<you>/alien-defender.git
git push -u origin main
```

## 3. Check the workflows
Open the **Actions** tab. You should see:

| Workflow | When it runs | What it does |
|---|---|---|
| **CI** | every push and pull request | lint (ruff) + tests (pytest) + headless self-test on Python 3.10 / 3.12 / 3.13 |
| **Release build** | when you push a tag like `v1.0.0` | builds Windows, macOS and Linux versions and attaches them to a GitHub Release |
| **To-do list to issues** | you click *Run workflow* | creates issues from the Backlog in `docs/TODO.md` (tick *dry run* first) |

Go to **Settings -> Actions -> General -> Workflow permissions** and choose **Read and write permissions** so releases and issues work.

## 4. Make a release
```bash
git tag v1.0.0
git push origin v1.0.0
```
After a few minutes the **Releases** page has `AlienDefender-Windows.zip`, `-macOS.zip` and `-Linux.zip`.
(The macOS build is not code-signed, so macOS may ask you to right-click -> Open the first time.)

## 5. Working with the to-do list
- `docs/TODO.md` is your checklist. Edit it right on GitHub and tick items with `[x]`.
- For a board view: **Projects -> New project -> Board**, then add the issues the to-do workflow created.

## Troubleshooting
- **CI fails on `ruff`**: run `ruff check . --fix` locally and commit.
- **Release build fails**: open the failed job; the tests run first, so a red test is the usual reason.
- **No sound on your PC**: Settings -> check Mute is OFF; the game still works without an audio device.
