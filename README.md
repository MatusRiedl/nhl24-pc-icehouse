<img src="docs/images/icon.png" width="150" align="right" alt="NHL 24 Icehouse">

# 🏒 ICEHOUSE: NHL 24 on PC

**Choose the folder with your NHL 24 PKGs. ICEHOUSE installs the game, updates it to 1.60 and starts it.**

A launcher by [ICEHOUSE and Puck Peak](#-credits), with [nhl24pc](https://github.com/HajDEO/nhl24pc) by HajDEO as the game engine.

[![Download](https://img.shields.io/badge/Download-Releases-1fe3e0?style=for-the-badge)](https://github.com/MatusRiedl/nhl24-pc-icehouse/releases/latest)

> **You need your own copy of NHL 24.** ICEHOUSE has no game files and doesn't tell you where to get them.

Discord: [Puck Peak](https://gg.puckpeak.com) · [Ice House](https://discord.gg/CjRw5SpDd2)

[What's new](CHANGELOG.md) · [Known issues](#-known-issues) · [Build it yourself](#-build-it-yourself) · [Licences](THIRD-PARTY.txt)

## 🚀 Get started

1. Download [`NHL-24-Icehouse.exe`](https://github.com/MatusRiedl/nhl24-pc-icehouse/releases/latest/download/NHL-24-Icehouse.exe) and put it in a folder of its own on a drive with about 45 GB free.
2. Start it and press **Choose PKG folder**. Point to the folder with your base game and 1.60 update, as PKGs or in a zip, 7z or rar.
3. Wait. ICEHOUSE puts the game engine in place and installs both PKGs.
4. Press **Play NHL 24**.

More in [QUICKSTART](QUICKSTART.md).

## ✨ What you get

| | |
|---|---|
| ![Play](docs/images/play.png) | ![Lines](docs/images/lines.png) |
| ![Ratings](docs/images/ratings.png) | ![Controls](docs/images/controls.png) |

**Set-up**
- 📦 One choice: your PKG folder. File names don't matter, zip, 7z and rar are unpacked for you, and your files are only read
- 🔁 If the update is missing, ICEHOUSE says so and goes on when you add it
- 🔒 Every download is checked before it is used

**Rosters, by ICEHOUSE**
- 🏒 Trades, numbers, ratings, X-Factors and every line, saved into the game and read back to check
- 🔁 Trades of several players at once, and whole rosters edited in Excel
- ✅ A check for mistakes before every save, and your own edits stay after a roster update
- 📈 Player ratings from this week's real NHL games, worked out every Monday if you like
- 🔄 Rosters and lines compared with NHL.com and the AHL. Utah plays in Arizona's place, and a team left short calls up players from its farm team
- ↩️ **Put back the game's roster** undoes all of it

**Play**
- 🎮 Your choice of engine: nhl24pc, ICEHOUSE's build, or a shadPS4 emulator you have
- 💾 Your saves are backed up before every Play. The newest 10 stay. Put any of them back, or copy them to another engine
- 🖥️ Display mode, window size, FSR, sharpening, VSync, a frame rate limit up to 144 and more on one page
- ⚡ DLSS on NVIDIA RTX cards, and up to 4x frame generation (2x on RTX 40), with NVIDIA's files downloaded for you or your own
- 🧪 DLSS 5 on NVIDIA RTX cards, experimental, with our file or your own
- ⌨️ Every key, and the dead zone of both sticks

**Multiplayer (early test, this branch only)**
- 🌐 Save a player name once, see the server, press **Play online**. The launcher writes the files that the online engine needs
- 🧱 Online play has its own engine, saves and settings. Your own engine and saves stay as they are
- 🔁 A warning when your game has roster edits: online play is only tested with the game's own roster

## ⚠️ Known issues

- **Microsoft Defender blocks HajDEO's own download of nhl24pc v0.9.5.** ICEHOUSE comes with our build of the same source, without the `launcher.exe` that most antivirus programs flag. If your antivirus blocks a file, ICEHOUSE stops and tells you; it never works around antivirus.
- **The roster tools need one file from your own ICEHOUSE roster launcher** (`oo2core_9_win64.dll`). It is a commercial library that we may not give out.
- **NHL 24 doesn't have every player of today.** A roster update leaves out those it lacks, and can leave two players with the same number or an AHL team short of a goalie. **Check** on Roster lists what is left.
- **A custom roster made in the game hides roster edits.** ICEHOUSE tells you and can set it aside, after a backup.
- **DLSS 5 redraws the finished picture**, menus and score too, and is heavy on the graphics card. Its file (263 MB) is downloaded when you first switch it on. It was tried on an RTX 5080 only.
- **DLSS and frame generation need our build of the engine**, which comes with ICEHOUSE. NVIDIA's files (36 MB) are downloaded from Puck Peak's server when you first switch one on, or you choose your own on the Graphics tab. Frame generation also needs hardware-accelerated GPU scheduling in Windows and turns VSync off.
- **Multiplayer is an early test.** The online engine, its game patches and the server address are not in this repository or in the released exe. Without them the Multiplayer tab says "Not installed".
- This is a first version, tried on one PC.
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

To pack online play in too, run this before `build.ps1`. The kit folder holds `server.json`, `nhl24-online.xml` and `config.default.json`:

```powershell
python packaging\zip_online.py <online engine folder> <its licence file> <kit folder> build\icehouse-online.zip
```

`build.ps1` runs the tests and makes `dist\NHL 24 Icehouse.exe`. Our changes to the game engine are in [engine](engine/README.md). To run from source: `python -m icehouse`. Its files then go to `run\`.

### Try online play in a launcher you already have

1. Close the game and the launcher, and rename your `NHL-24-Icehouse.exe` so you can go back.
2. Put your own build, with online play packed in, in its place. It adds `engines\icehouse-online`, with its own saves and settings. Your own engine isn't touched.
3. Put back the game's roster on the **Roster** tab. A game with other mods needs a clean copy: put the launcher in an empty folder and choose your PKG folder.
4. On **Multiplayer**, save a player name and press **Play online**.

A build with online play packed in doesn't offer launcher updates, because the released launcher has no online play. To go back, put the old exe back.

## 🙏 Credits

- **ICEHOUSE**: rosters, lines and ratings
- **Puck Peak**: the launcher
- **[HajDEO](https://github.com/HajDEO/nhl24pc)**: nhl24pc, the game engine, built on **[shadPS4](https://github.com/shadps4-emu/shadPS4)**

Other games: [NHL Legacy](https://github.com/MatusRiedl/nhl-legacy-pc-online-blueline) · [NHL 19](https://github.com/MatusRiedl/nhl19-pc-online-overtime) · [NHL 27](https://github.com/MatusRiedl/nhl27-pc-faceoff)

Not affiliated with EA SPORTS, the NHL or Sony.
