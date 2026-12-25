# How to make the next version

The project folder holds only the program: source, tests, ICEHOUSE's launcher folder and one engine zip. **No game files.** The installed game, its saves and your own launcher live in a folder outside the project. Delete test copies of the game when the test is over.

## What has to be on the PC
| What | Where | When |
|---|---|---|
| Python 3.11 | installed | always; `build.ps1` makes `.venv` by itself |
| `NHL24-PC-v*-icehouse.zip`, exactly one | `engine-build\` | always. It is inside the newest exe; to make it again see [engine](../engine/README.md) |
| `helper\out` | made by `packaging\build_helper.ps1` | always |
| .NET 8 SDK and `IceHouseLauncher-*` | installed, project folder | only when something in `helper\` changes |
| `build\icehouse-online.zip` | made by `packaging\zip_online.py` | for the Multiplayer tab |
| Visual Studio 2022 Build Tools (C++ Clang), CMake, Ninja | installed | only when the engine changes |

## Steps
1. Work on a branch and open a pull request to `main`. One approval is needed.
2. Set the new number in `icehouse/__init__.py` and write what changed for players in `CHANGELOG.md`.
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

8. Open the version before it and press **Update**: it must come back as the new one, with saves and settings unchanged.
9. Clean up: delete `dist`, the engine's source and build folders in `engine-build`, and test folders. Keep the one engine zip.

## Rules
- One file per release, `NHL-24-Icehouse.exe`. Name `NHL 24 Icehouse v<version>`, tag `v<version>`, never marked pre-release: every launcher asks GitHub for the latest full release.
- A published release can't be changed. A mistake means a new version.
- Never in git or a release: game files, PKGs, saves, logs, Oodle, NVIDIA's files, ICEHOUSE's DLLs, personal paths. The online server's address is not in git either.
