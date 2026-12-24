# 🏒 ICEHOUSE: NHL 24 on PC

**Choose the folder with your NHL 24 PKGs. ICEHOUSE installs the game, updates it to 1.60 and starts it.**

A launcher by [ICEHOUSE and Puck Peak](#-credits), with [nhl24pc](https://github.com/HajDEO/nhl24pc) by HajDEO as the game engine.

> **In development.** There is no download yet. The first version will be on the Releases page.
>
> **You need your own copy of NHL 24.** ICEHOUSE has no game files and doesn't tell you where to get them.

[What's new](CHANGELOG.md) · [Known issues](#-known-issues) · [Build it yourself](#-build-it-yourself) · [Licences](THIRD-PARTY.txt)

## 🚀 Get started

1. Put `ICEHOUSE.exe` in a folder of its own on a drive with about 45 GB free.
2. Start it and press **Choose PKG folder**. Point to the folder with your base game and 1.60 update.
3. Wait. ICEHOUSE downloads the game engine, checks it, and installs both PKGs.
4. Press **Play NHL 24**.

More in [QUICKSTART](QUICKSTART.md).

## ✨ What you get

| | |
|---|---|
| ![Play](docs/images/play.png) | ![Lines](docs/images/lines.png) |
| ![Ratings](docs/images/ratings.png) | ![Controls](docs/images/controls.png) |

**Set-up**
- 📦 One choice: your PKG folder. File names don't matter, and your PKGs are only read
- 🔁 If the update is missing, ICEHOUSE says so and goes on when you add it
- 🔒 Every download is checked before it is used

**Rosters, by ICEHOUSE**
- 🏒 Trades, numbers, ratings, X-Factors and every line, saved into the game and read back to check
- 📈 Player ratings from this week's real NHL games
- 🔄 Rosters and lines compared with NHL.com and the AHL
- ↩️ **Put back the game's roster** undoes all of it

**Play**
- 🎮 Your choice of engine: nhl24pc, ICEHOUSE's build, or a shadPS4 emulator you have
- 💾 Your saves are backed up before every Play. The newest 10 stay. Put any of them back, or copy them to another engine
- 🖥️ Display mode, window size, FSR, sharpening, VSync and more on one page
- ⌨️ Every key, and the dead zone of both sticks

## ⚠️ Known issues

- **Microsoft Defender blocks the download of nhl24pc v0.9.5**, so set-up stops there. ICEHOUSE never works around antivirus. Our own build of the same source is not blocked here; ICEHOUSE uses it once it is on our Releases page.
- **The roster tools need one file from your own ICEHOUSE roster launcher** (`oo2core_9_win64.dll`). It is a commercial library that we may not give out.
- **A custom roster made in the game hides roster edits.** ICEHOUSE tells you and can set it aside, after a backup.
- ICEHOUSE's build and shadPS4 can be added, but NHL 24 has not been tried with them from this launcher.
- The European version (CUSA37934) is untested.

## 🔧 Build it yourself

Windows 10 or 11 with Python 3.11 and the .NET 8 SDK. ICEHOUSE's roster launcher (2026-12-24 v5) goes into the project folder first; its files are not in this repository.

```powershell
powershell -ExecutionPolicy Bypass -File packaging\build_helper.ps1
```

```powershell
powershell -ExecutionPolicy Bypass -File packaging\build.ps1
```

This runs the tests and makes `dist\ICEHOUSE.exe` and the zip for players. To run from source: `python -m icehouse`. Its files then go to `run\`.

## 🙏 Credits

- **ICEHOUSE**: rosters, lines and ratings
- **Puck Peak**: the launcher
- **[HajDEO](https://github.com/HajDEO/nhl24pc)**: nhl24pc, the game engine, built on **[shadPS4](https://github.com/shadps4-emu/shadPS4)**

Not affiliated with EA SPORTS, the NHL or Sony.
