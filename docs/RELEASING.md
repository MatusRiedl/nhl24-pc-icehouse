# How to make the next version

The project folder holds everything: source, tests, ICEHOUSE's launcher folder, one engine zip and, in `run\`, the playable copy. `run\` is your own launcher with the installed game, its saves and settings. It is **not in git and must never be**. It is also the only copy: never delete it in a clean-up and never run `git clean -x` here. Delete test copies of the game when the test is over.

## What has to be on the PC
| What | Where | When |
|---|---|---|
| Python 3.11 | installed | always; `build.ps1` makes `.venv` by itself |
| `NHL24-PC-v*-icehouse.zip`, exactly one | `engine-build\` | always. It is inside the newest exe; to make it again see [engine](../engine/README.md) |
| `helper\out` | made by `packaging\build_helper.ps1` | always |
| Launcher, game and saves | `run\` | to play and test. `python -m icehouse` uses this same folder, so it changes the real saves; set `ICEHOUSE_HOME` to another folder for risky tests |
| .NET 8 SDK and `IceHouseLauncher-*` | installed, project folder | only when something in `helper\` changes |
| `build\icehouse-online.zip` | made by `packaging\zip_online.py` | for the Multiplayer tab |
| `build\mods-server.txt` | one line: the address of the folder with the mod packages | for downloads on the Mods tab. Without it the tab only takes files |
| `build\chel-patches.xml` | the patches behind the switches for Ones Now and World of CHEL | without it those switches are not there. Never in git |
| Visual Studio 2022 Build Tools (C++ Clang), CMake, Ninja | installed | only when the engine changes |

## Steps
1. Work on a branch and merge it into `main` when its tests pass. The owner's own work goes straight to `main`; collaborators send pull requests (GitHub asks for one from everybody but the owner).
2. Set the new number in `icehouse/__init__.py` and write what changed for players in `CHANGELOG.md`. Make its banner too: the words go in `packaging/banner/words.js`, then `node packaging/banner/render.js <version>`. With the release, not before it, it goes at the top of `README.md`, `CHANGELOG.md` and the text of the release, and "(not released yet)" comes off.
3. Engine changed? Make the new patch and update `engine/` **before** the release: its licence (GPL) asks for the source of exactly the engine in the exe. Raise the engine's number too, or players keep the old one.
4. Build. It runs all tests first. Close NHL 24 before.

```powershell
powershell -ExecutionPolicy Bypass -File packaging\build.ps1
```

5. Start `dist\NHL 24 Icehouse.exe` in an empty folder. Look at every tab that changed, and play a match when the engine or game files are involved.
6. Commit, push and merge. Then, on `main`, make the draft. `<text.md>` is the text of the release; the last release shows how it should look.

```powershell
python packaging\release.py draft "dist\NHL 24 Icehouse.exe" <text.md>
```

7. Read the draft on GitHub. The owner says go, then:

```powershell
python packaging\release.py publish
```

8. Open the version before it (yours is `run\NHL 24 Icehouse.exe`) and press **Update**: it must come back as the new one, with saves and settings unchanged.
9. Clean up: delete `dist`, the engine's source and build folders in `engine-build`, and test folders. Keep the one engine zip and `run\`.

## Launchers for the online test
B5nny gives testers a launcher with the address of the test server in it (`"test": true` in its `server.json`). It leaves the address in `online\kept` beside itself, and a released launcher that has no address goes on with that one. So testers can press **Update** like everybody else, and the address stays out of releases.

- A test launcher asks the source of the release (`icehouse/online.py` at the tag `v<number>`) for the line `KEPT = `. Without it the release is not offered, because their online play would end. So the tag must be on the source that the exe was made from.
- A release with a server in `build\icehouse-online.zip` uses that one, for testers too.

## A new mod package
Players get a small package: what is in their own game already is copied from there.

1. Make it small. It needs numpy, the package from ICEHOUSE and an unchanged game folder, which is only read:

```powershell
python packaging\slim_mod.py <package.cimspkg> <folder that holds game> <small.cimspkg> --work <folder with free space>
```

2. Put it in a **copy** of the game with the launcher (Mods tab, Choose file), play a match, then remove it again.
3. Put it on the server under the name that this prints, and check the address:

```powershell
python packaging\list_mod.py <small.cimspkg>
```

4. Commit `mods/latest.json` to `main`. Every launcher offers the package as soon as that is on `main`.

## Rules
- One file per release, `NHL-24-Icehouse.exe`. Name `NHL 24 Icehouse v<version>`, tag `v<version>`, never marked pre-release: every launcher asks GitHub for the latest full release.
- A published release can't be changed. A mistake means a new version.
- Never in git or a release: game files, PKGs, saves, logs, Oodle, NVIDIA's files, ICEHOUSE's DLLs, personal paths. The addresses of the online server and the mod server are not in git either.
