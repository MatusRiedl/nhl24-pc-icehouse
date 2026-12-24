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
| 1 | Window, engine download, PKG folder to ready | Built, tested with a stand-in engine. First real try 2026-12-24: **Defender quarantined the engine download**, no PKG read yet |
| 2 | Play: engines, launch, settings, backups, crash notice | Built, tested with stand-ins. No real launch yet |
| 3 | Go/no-go for the IceHouse helper | Not started, needs the .NET 8 SDK |
| 4 | Roster, Lines, Ratings, Updates | Pages say "not in this version yet" |
| 5 | Graphics and Controls | Graphics built, not checked in the game. Controls not started |
| 6 | Packaging, launcher updates, report, licences | Build script only |
| 7 | Release | Not started |

**Blocked: antivirus.** Microsoft Defender (signatures 1.467.149.0) quarantines `NHL24-PC-v0.9.5.zip` as
`Trojan:Win32/Suschil!rfn`. VirusTotal: zip 7/64 (10 days old, Microsoft clean then), inside it `launcher.exe` 24/63
(scanned today) and `nhl24.exe` 1/67 (2026-12-20). We only need `nhl24.exe`. Not proven to be a false alarm. The launcher never works around
antivirus and never asks players to turn it off; it says what happened. Way out: a clean release from HajDEO, best one zip
without `launcher.exe`, built on GitHub Actions; or our own build of `nhl24.exe` from the source.

Open: which exit code nhl24pc gives when its window is closed (the crash notice depends on it); copying saves between
engines (planned, not built); PKG or launcher folders with letters outside the PC's own code page (nhl24pc may not
open them); Faceoff's blank-window guard (RTSS); the licence of this repository; Discord and Ko-fi links; app icon.

## Next 3 steps
1. Make the private GitHub repository and push.
2. Get an nhl24pc that Defender accepts (see Blocked), then the first real install and the first real launch.
3. .NET 8 SDK and the small helper test (milestone 3).
