# Plan

The approved plan and the research are in `docs/` on the owner's PC (not in git: they hold local paths).

## Decisions
- Name ICEHOUSE, "Made together with Puck Peak". Cyan look, from `mockup/` (the reference for the tabs not built yet; its three-step first run is out of date, the real page has one step).
- Python, pywebview and PyInstaller; plain HTML, CSS and JS. The page keeps no facts: it draws `api.state()`.
- nhl24pc is the main engine and always the one that unpacks PKGs. Players can add ICEHOUSE's build or shadPS4.
- One choice in the first run: the PKG folder. 1.60 is needed before Play.
- nhl24pc started with `--game` does not load its NHL 24 patch by itself, so we also pass `--patch`.
- PKGs unpack into a work folder beside the game folder, renamed when complete.
- Nothing is written while any engine runs. Unknown keys in the engine's `config.json` stay.
- An added engine without its own `user\config.json` keeps its settings to itself: the shared shadPS4 folder is never written.
- ICEHOUSE's four extra graphics switches stay hidden until we have that build and know their values.
- IceHouse's own tools come in through a .NET 8 helper around `NHL27Kit.Core.dll` (milestone 3 is the go/no-go).

## Status (2026-12-24)
| # | Milestone | Status |
|---|---|---|
| 0 | Repository | Local commit done. GitHub repository not made yet |
| 1 | Window, engine download, PKG folder to ready | Built, tested with a stand-in engine. Real PKGs installed to 1.60 on 2026-12-24 with our own engine build; the engine download is blocked by Defender |
| 2 | Play: engines, launch, settings, backups, crash notice | Built, tested with stand-ins. No real launch yet |
| 3 | Go/no-go for the IceHouse helper | Not started, needs the .NET 8 SDK |
| 4 | Roster, Lines, Ratings, Updates | Pages say "not in this version yet" |
| 5 | Graphics and Controls | Graphics built, not checked in the game. Controls not started |
| 6 | Packaging, launcher updates, report, licences | Build script only |
| 7 | Release | Not started |

**Engine and antivirus.** Microsoft Defender quarantines HajDEO's `NHL24-PC-v0.9.5.zip` as `Trojan:Win32/Suschil!rfn`. Most
VirusTotal flags are on its `launcher.exe`, which we don't need. Not proven to be a false alarm. `packaging/build_engine.ps1`
builds `nhl24.exe` from the same v0.9.5 source without `launcher.exe`; Defender (same signatures, 1.467.149.0) finds nothing.
The launcher still downloads HajDEO's zip, so **players are still blocked** until it gets a clean download: either
HajDEO publishes one, or we host our build (GPL 2.0: with its licence and the source link). The launcher never works around antivirus.

Open: which exit code nhl24pc gives when its window is closed (the crash notice depends on it); copying saves between
engines (planned, not built); PKG or launcher folders with letters outside the PC's own code page (nhl24pc may not
open them); Faceoff's blank-window guard (RTSS); the licence of this repository; Discord and Ko-fi links; app icon.

## Next steps
1. Make the private GitHub repository and push.
2. First real launch of the installed game, with the engine built here.
3. Decide where players get a clean engine (see above), and point the launcher at it.
4. .NET 8 SDK and the small helper test (milestone 3).
