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
- Our releases carry four files: `NHL-24-Icehouse-v<ver>.zip` (launcher updates), `NHL24-PC-v<ver>-icehouse.zip` (our build of nhl24pc, preferred over HajDEO's zip), its source, and `NHL24-NVIDIA-files-<n>.zip`.
- DLSS and frame generation are in our build of the engine only (0.9.5.2). NVIDIA's files are never in git and are fetched when first switched on.
- ICEHOUSE's tools are corrected in memory by the helper (`helper/Fixes.cs`, `Originals.cs`, `Rollback.cs`); its files stay as they are. A save is all or nothing, undo ends exactly at the game's own files.
- The player's own edits are kept in `roster-tools/my-edits.json` and go back after an update, except where the update moved the player elsewhere.
- Our build of the engine is inside `NHL 24 Icehouse.exe` too, so the first set-up needs no download. Updates are still downloaded.
- Top left: Puck Peak's app dock (NHL Legacy, NHL 19, NHL 27) from the shared kit. Both Discords and Ko-fi are in About on the Updates tab, not in the header (owner, 2026-12-24).
- The program is `NHL 24 Icehouse.exe` with the owner's badge as icon; the release zip is `NHL-24-Icehouse-v<ver>.zip`. The logo in the window stays ICEHOUSE.
- Dropdown lists are drawn in the page (`web/picker.js`): WebView2's own list window stayed invisible on the owner's PC.
- The US game has English and French only, so the page offers only those for it.
- Weekly ratings and the roster check on start are off until the player switches them on, and only look: nothing is written without a click.
- Render resolution is left out: the game keeps drawing 1920x1080 whatever it is set to. The frame rate limit is in: 120 fps in a match at the right clock speed.
- Weekly ratings are ICEHOUSE's with three changes of ours (`helper/Ratings.cs`): an age step, falls down to -8 instead of -6 and not slowed for men who play, calmer goalies. Tests: `docs/notes/ratings.md`.
- Motion (clicks, slides, slight background) comes as `mockup/motion/motion.css` and `motion.js`, on top of the approved look. Not in the launcher until the owner approves the mockup.
- DLSS 5: off at first, any RTX card. Its model is never in our zip: from Puck Peak's server (checked by SHA-256) or the player's own file, kept in `dlss5/` beside the exe.
- A new player starts with full screen and 1080p (`config.FIRST`); settings that exist are never changed.
- The page is changed in place (`patch` in `app.js`), and a pick shows at once (`usePick` in `ui.js`): making the page again was the second blink.
- The owner's own exe is `run/NHL 24 Icehouse.exe`, with one Desktop shortcut. Each new build replaces that same file.
- Online play is made by another developer, who joins the repository once it is public.
- A custom roster made in the game hides roster edits: the page says so and can set it aside after a backup.

## Status (2026-12-24)
| # | Milestone | Status |
|---|---|---|
| 0 | Repository | Done: `MatusRiedl/nhl24-pc-icehouse`, private until the release |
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
| 6f | Motion | Mockup made, waits for the owner's yes |
| 7 | Release | Draft `v0.1.0` on GitHub with its text. Waits for its four files and the owner's Publish |

**Engine and antivirus.** Microsoft Defender quarantines HajDEO's `NHL24-PC-v0.9.5.zip` as `Trojan:Win32/Suschil!rfn`. Most
VirusTotal flags are on its `launcher.exe`, which we don't need. Not proven to be a false alarm. `packaging/build_engine.ps1`
builds `nhl24.exe` from the same v0.9.5 source without `launcher.exe`; Defender finds nothing in it. The owner said yes
to hosting our build (2026-12-24). It goes on our release with its licence and its full source (`packaging/zip_source.py`).
Since our build is inside the exe, players no longer depend on that download for the first set-up. The release must not be marked pre-release: the launcher asks GitHub for the
latest full release. The launcher never works around antivirus.

Open: the licence of this repository; replacing Oodle; the European version; PKG or
launcher folders with letters outside the PC's own code page.

## Next steps
1. Owner: approve the motion mockup (`mockup/motion.html`, made by `mockup/motion/build.py`). Then: both files into `icehouse/web`, loaded by `index.html` and `tools/index.html`, new exe, new check of every tab.
2. Put the new text and file names (engine 0.9.5.2) into the draft release on GitHub: it still has the old ones. Owner: add the four files, then make the repository public and press Publish.
3. After that: first start from the public release on a clean PC, up to Ready to play.
4. If wanted: Puck Peak's league translation for AHL, junior and European players, and one nightly ratings file from puckpeak.com.
5. Ask ICEHOUSE for: their nhl24 build, the mod files behind their unused mod switches, what the Stats tab should show, a Discord application id. Send them the bugs we corrected (listed in `helper/Fixes.cs`, `Originals.cs` and `Rollback.cs`). Gaps: `docs/notes/icehouse-gaps.md`.
