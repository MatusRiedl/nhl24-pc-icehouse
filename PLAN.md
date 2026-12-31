# Plan

One launcher for NHL 24 on PC, by ICEHOUSE, Puck Peak and B5nny: choose the PKG folder, play, edit rosters, later play online. How to make a version: [docs/RELEASING.md](docs/RELEASING.md). What each version brought: [CHANGELOG.md](CHANGELOG.md).

## Where it stands (2026-12-31)
v0.1.3 is prepared but on hold (the public version is 0.1.2): one Play button, online play with an allowed mod, switches for Ones Now and World of CHEL.

v0.1.2 is public: the Mods tab with the Center Ice mod (1.38 GB from our own server, checked against `mods/latest.json`) and PS4 Pro mode. A period with the mod ran without a crash. Play online is off, because the exe has no address of the online server.

## Next steps
1. Online: when B5nny's server answers, sign in, then a match between two homes. Then pack the address and switch Play online on.
2. The mod takes 17 GB on the drive. About 10 GB of that looks like leftovers that no index file of the game names: make a package without them and play with it.
3. Choose parts of the mod, not only gameplay. The parts share the game's big files, so this needs a new tool.
4. A licence for our own code (owner), and a first start on a clean PC.

Later: replace Oodle, try the European version, Puck Peak's data for AHL, junior and European players. Ask ICEHOUSE for their engine build, the mod files behind their unused switches and what the Stats tab should show. Tell HajDEO about the crash fix (`src/core/cpu_patches.cpp` in our patch) and ICEHOUSE about the bugs corrected in `helper/`.

## Who does what
- ICEHOUSE (rosters, mod packages), B5nny (online) and Puck Peak (launcher) are equal partners. The owner's own work goes straight to `main`; collaborators send pull requests.
- Only the owner publishes: a personal repository has one owner.

## Folders
- In git: `icehouse` (launcher), `helper` (roster tools), `engine` (our patch), `packaging`, `tests`, `docs`.
- Only on the owner's PC: `run` (playable launcher, game, saves: never delete), `engine-build` and `build` (parts for the exe), `IceHouseLauncher-*` (needed to build the helper).
- The two PKGs stay outside the project, in the folder chosen in the launcher.

## How it works
- **Launcher:** Python, pywebview, PyInstaller; plain HTML, CSS and JS. The page keeps no facts, it draws `api.state()` and is changed in place (`patch` in `app.js`).
- **Engine:** HajDEO's nhl24pc v0.9.5 with our changes (`engine/`), only from inside our exe. A newer launcher installs its engine by itself. Players can add ICEHOUSE's build or shadPS4; we never change those.
- **Start:** `--game` alone does not load the NHL 24 patch, so `--patch` is passed too.
- **Install:** PKGs unpack into a work folder and are renamed when complete. 1.60 is needed before Play.
- **Roster tools:** ICEHOUSE's own code in a .NET 8 helper, tied to their launcher 2026-12-24 v5 (`build_helper.ps1` stops for another one) and corrected in memory by `Fixes.cs`, `Originals.cs`, `Rollback.cs`. A save is all or nothing, undo ends at the game's own files. The player's edits are in `roster-tools/my-edits.json` and go back after an update.
- **Weekly ratings:** ICEHOUSE's, with an age step, falls down to -8 and calmer goalies (`Ratings.cs`).
- **Online:** B5nny's changes in the same engine, active only with `user/icehouse_online.json`, installed a second time in `engines/icehouse-online` with its own saves.
- **Mod packages** (`mods.py`) can change any file beside the game, programs too.

## Decisions to keep
- Nothing is written while an engine runs. Unknown settings stay. Settings that exist are never changed. Backups before every write.
- Oodle and NVIDIA's files are never packed. NVIDIA's come from Puck Peak's server, checked by SHA-256, or from the player.
- Weekly ratings and the roster check are off at first and only look; nothing is written without a click.
- Left out on purpose: render resolution (the game always draws 1920x1080), PS4 Pro mode (black screen), HDR (untested), ICEHOUSE's four picture switches (need their build).
- Lists are drawn in the page (`web/picker.js`), because WebView2's own stayed invisible on one PC. The background rests while a game runs.
- Microsoft Defender flags HajDEO's own zip because of its `launcher.exe`. Our build has none. The launcher never works around antivirus.
- `helper/Ratings.cs` numbers were tested on 2026-12-24 with two dates and an old saved week.
