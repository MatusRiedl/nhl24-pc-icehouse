# Plan

The approved plan and the research are in `docs/` on the owner's PC (not in git: they hold local paths).

## Decisions
- Name ICEHOUSE, "Made together with Puck Peak". Cyan look, from `mockup/` (its three-step first run is out of date, the real page has one step).
- Python, pywebview and PyInstaller; plain HTML, CSS and JS. The page keeps no facts: it draws `api.state()`.
- nhl24pc is the main engine and always the one that unpacks PKGs. Players can add ICEHOUSE's build or shadPS4.
- One choice in the first run: the PKG folder. 1.60 is needed before Play.
- nhl24pc started with `--game` does not load its NHL 24 patch by itself, so we also pass `--patch`.
- PKGs unpack into a work folder beside the game folder, renamed when complete.
- Nothing is written while any engine runs. Unknown keys in the engine's `config.json` stay.
- An added engine without its own `user\config.json` keeps its settings to itself: the shared shadPS4 folder is never written.
- ICEHOUSE's four extra graphics switches stay hidden until we have that build and know their values.
- ICEHOUSE's own tools and page run in a .NET 8 helper (`icehouse-engine.exe`), packed in the exe and unpacked on first use. It is tied to ICEHOUSE's launcher 2026-12-24 v5: `build_helper.ps1` stops for any other version.
- Oodle (`oo2core_9_win64.dll`) is never packed. The player points to their own ICEHOUSE folder.
- A release carries one file, `NHL-24-Icehouse.exe`, like Faceoff and Overtime (owner, 2026-12-24). The tag is its version. `packaging/release.py` uploads and publishes it.
- The engine comes only from inside our exe: HajDEO's newer versions are not offered, a newer engine arrives with a newer launcher. Our changes to its source are in `engine/` as one patch (GPL).
- DLSS and frame generation are in our build of the engine only (0.9.5.2). NVIDIA's files are never in git, on a release or in the exe: `NHL24-NVIDIA-files-1.zip` comes from Puck Peak's server (`/app/packs/`, checked by SHA-256) when first switched on, or the player picks their own on the Graphics tab.
- ICEHOUSE's tools are corrected in memory by the helper (`helper/Fixes.cs`, `Originals.cs`, `Rollback.cs`); its files stay as they are. A save is all or nothing, undo ends exactly at the game's own files.
- The player's own edits are kept in `roster-tools/my-edits.json` and go back after an update, except where the update moved the player elsewhere.
- Our build of the engine is inside `NHL 24 Icehouse.exe` too, so the first set-up needs no download.
- Top left: Puck Peak's app dock (NHL Legacy, NHL 19, NHL 27) from the shared kit. Both Discords and Ko-fi are in About on the Updates tab, not in the header (owner, 2026-12-24).
- The program is `NHL 24 Icehouse.exe` with the owner's badge as icon. The logo in the window stays ICEHOUSE.
- Dropdown lists are drawn in the page (`web/picker.js`): WebView2's own list window stayed invisible on the owner's PC.
- The US game has English and French only, so the page offers only those for it.
- Weekly ratings and the roster check on start are off until the player switches them on, and only look: nothing is written without a click.
- Render resolution is left out: the game keeps drawing 1920x1080 whatever it is set to. The frame rate limit is in: 120 fps in a match at the right clock speed.
- Weekly ratings are ICEHOUSE's with three changes of ours (`helper/Ratings.cs`): an age step, falls down to -8 instead of -6 and not slowed for men who play, calmer goalies. Tests: `docs/notes/ratings.md`.
- Motion (clicks, slides, slight background): approved 2026-12-24, in `icehouse/web/motion.css` and `motion.js`, loaded by both pages. Different from `mockup/motion/`: a press lights up once, a new tab never starts from an empty page, and the background moves 30 times a second, only while the launcher is in front and no game runs.
- DLSS 5: off at first, any RTX card. Its model is never in our exe: from Puck Peak's server (checked by SHA-256) or the player's own file, kept in `dlss5/` beside the exe.
- A new player starts with full screen and 1080p (`config.FIRST`); settings that exist are never changed.
- The page is changed in place (`patch` in `app.js`), and a pick shows at once (`usePick` in `ui.js`): making the page again was the second blink.
- The owner's own exe is `run/NHL 24 Icehouse.exe`, with one Desktop shortcut. Each new build replaces that same file.
- Online play is made by B5nny, invited to the repository with write access (2026-12-25). ICEHOUSE (`shutoutmexican30`) is invited with the same access (2026-12-25). `main` takes pull requests with one approval, version tags are the owner's, and releases cannot be changed once published (from the next one on; v0.1.0 is older than that rule).
- Online play uses the same engine as offline play: B5nny's changes moved into our build as 0.9.5.3, active only with `user/icehouse_online.json`. The launcher installs that engine a second time in `engines/icehouse-online` with its own settings and saves, so offline play is not touched.
- The next version is 0.1.1, on the branch `release-0.1.1`. It is prepared as a draft and published only when the owner says so.
- Mod packages (`icehouse/mods.py`) are ICEHOUSE's, from pull request 2, in 0.1.1. They can hold any file beside the game, programs too, so players should only use ones they trust.
- A newer launcher installs the engine inside it on start, without a click; the launcher itself still asks.
- A release is called `NHL 24 Icehouse v<version>`, like the first one.
- A custom roster made in the game hides roster edits: the page says so and can set it aside after a backup.

## Status (2026-12-25)
| # | Milestone | Status |
|---|---|---|
| 0 | Repository | Done: `MatusRiedl/nhl24-pc-icehouse`, public since 2026-12-24 |
| 1 | Window, engine download, PKG folder to ready | Done with the real PKGs. The packed exe installed our engine zip from a local stand-in for our releases page |
| 2 | Play: engines, launch, settings, backups, crash notice | Works with nhl24pc in the real game. ICEHOUSE's build and shadPS4 only with stand-ins: we have no copy |
| 3 | Go/no-go for the ICEHOUSE helper | Go |
| 4 | Roster, Lines, Ratings, Updates | Number and line change seen in the game, undo gives identical files. Weekly ratings applied and undone from the packed exe, and seen in the game. A roster update seen in the game (Marner in Vegas). Corrected after that: Arizona gets Utah's players, short teams call up from the farm |
| 5 | Graphics and Controls | Display mode, window size, FSR, sharpening, smooth menus (30 or 60 fps), shader cache, language and a changed key seen to work. PS4 Pro mode gives a black screen and HDR is untested, so both are hidden unless already on. Frame rate limit 120 seen in a match (90 and 144 not tried), FPS counter seen. The game runs with VSync on and with stable mode on; what they change was not measured. One player for all pads, motion and stick dead zones need a controller: not tried |
| 6 | Packaging, launcher updates, report, licences | Built. Tabs, report, self-update, Play, a ratings write and the real GitHub check done with the packed exe on this PC. The whole PKG install was run from source, from the packed exe up to 6 GB into the base game, then cancelled (fresh folder, PKGs elsewhere, no public release). Not tried on a clean PC |
| 6b | What ICEHOUSE's launcher had and ours not | Done: roster check on start, weekly ratings, run list, log window, priority, several game copies. Left: their four picture switches (need their build), Discord status and overlay |
| 6c | The owner's list: archives, DLSS and frame generation, Excel, kept edits, trades of several players, roster check, Ko-fi | Done. A real split 7z of the 1.60 update installed; zip and rar (whole and in parts) only with small test files, in the tests. A base game in an archive not tried. DLSS and 2x played in a match from the launcher at 60; DLSS at 120 and 4x tried apart. A 9-player trade and an Excel edit seen in the game, two whole teams swapped in the files. NVIDIA's download from the release can only be tried once it is public |
| 6d | Online play, live rink and replays | Assessed only: `docs/notes/online-assessment.md` |
| 6e | Better weekly ratings | Done: tested as of 30 April and today, with an old saved week, and with a made-up October. Applied and undone on a copy of the game. Not yet looked at in the running game. ICEHOUSE should hear about it |
| 6g | Owner's list of 24 December: one blink, round loading sign, full screen first, DLSS 5, About, Multiplayer tab | Done. DLSS 5 seen in a match alone, and together with DLSS and 2x frame generation (RTX 5080 only) |
| 6f | Motion | Done: checked frame by frame on every kind of click in the finished exe |
| 7 | Release | `v0.1.0` published 2026-12-24 18:35 UTC with one file, `NHL-24-Icehouse.exe` (sha256 8c98209a…). Downloaded without signing in: identical. Set-up of the engine, NVIDIA's files from the server and an exe-to-exe update tried with that exe |
| 8 | 0.1.1 with B5nny's online play | Draft on GitHub, not published. Launcher merged with ICEHOUSE's mod packages (124 tests), engine 0.9.5.3 built, Multiplayer tab checked in the packed exe. The exe has no server address, so Play online stays off. The new engine plays a match offline and signs in to a test server on this PC. Versus and two homes are **not tested yet** |
| 8b | Crash while a match loads | **In the public v0.1.0 (engine 0.9.5.2) too.** Seen twice in two tries with one set-up (1080p full screen, no DLSS, Capitals at Rangers); another set-up (DLSS, Vegas at Anaheim) got through. Cause: HajDEO's static patcher read some code from a wrong start and wrote into the middle of an instruction. Fixed in 0.9.5.3 (`src/core/cpu_patches.cpp`); the same match then played. HajDEO's own v0.9.5 has the same code and should hear about it |

**Engine and antivirus.** Microsoft Defender quarantines HajDEO's `NHL24-PC-v0.9.5.zip` as `Trojan:Win32/Suschil!rfn`. Most
VirusTotal flags are on its `launcher.exe`, which we don't need. Not proven to be a false alarm. `packaging/build_engine.ps1`
builds `nhl24.exe` from the same v0.9.5 source without `launcher.exe`; Defender finds nothing in it. The owner said yes
to hosting our build (2026-12-24). It is inside our exe; its source is HajDEO's v0.9.5 plus `engine/`.
Since our build is inside the exe, players no longer depend on that download for the first set-up. The release must not be marked pre-release: the launcher asks GitHub for the
latest full release. The launcher never works around antivirus.

Open: the licence of this repository; replacing Oodle; the European version; PKG or
launcher folders with letters outside the PC's own code page.

## Next steps
1. Owner decides: bring the crash fix to players now, as a version without online play (needs no answer from B5nny; its engine is 0.9.5.2 plus the fix), or wait for 0.1.1. Start the game once with a mod package in it.
2. 0.1.1 before publishing: a match between two PCs in two homes, B5nny's agreement on the engine source, the game patches and the server address, what to do about player names, and the owner's go. The engine source goes into `engine/` first (GPL).
3. Owner: a licence for our own code (the repository has none). First start from the public release on a clean PC.

Later: Puck Peak's league translation for AHL, junior and European players, and one nightly ratings file from puckpeak.com. Ask ICEHOUSE for their nhl24 build, the mod files behind their unused switches, what the Stats tab should show and a Discord application id, and send them the bugs we corrected (`helper/Fixes.cs`, `Originals.cs`, `Rollback.cs`).
