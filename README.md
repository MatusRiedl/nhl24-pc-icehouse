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

## ✨ What you get

**Set-up**
- 📦 One choice: your PKG folder. File names don't matter, and your PKGs are only read
- 🔁 If the update is missing, ICEHOUSE says so and goes on when you add it
- 🔒 Every engine download is checked before it is used

**Play**
- 🎮 Your choice of engine: nhl24pc, ICEHOUSE's build, or a shadPS4 emulator you have
- 💾 Your saves are backed up before every Play, and you can put any of the newest 10 back
- 🖥️ Display mode, window size, FSR, sharpening, HDR, VSync and more on one page

**Coming**
- 🏒 ICEHOUSE's rosters, lines and weekly ratings
- ⌨️ Keyboard and controller settings

## ⚠️ Known issues

- Not tried with the real game yet: the tests use a stand-in for the engine.
- Microsoft Defender blocks the download of nhl24pc v0.9.5, so set-up stops there. We are looking into it.
- ICEHOUSE's build and shadPS4 can be added, but NHL 24 has not been tried with them from this launcher.
- The European version (CUSA37934) is untested.

## 🔧 Build it yourself

Windows 10 or 11 with Python 3.11:

```powershell
powershell -ExecutionPolicy Bypass -File packaging\build.ps1
```

This runs the tests and makes `dist\ICEHOUSE.exe`. To run from source: `python -m icehouse`. Its files then go to `run\`.

## 🙏 Credits

- **ICEHOUSE**: rosters, lines and ratings
- **Puck Peak**: the launcher
- **[HajDEO](https://github.com/HajDEO/nhl24pc)**: nhl24pc, the game engine, built on **[shadPS4](https://github.com/shadps4-emu/shadPS4)**

Not affiliated with EA SPORTS, the NHL or Sony.
