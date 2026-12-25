# The game engine's source

`NHL 24 Icehouse.exe` has a build of [nhl24pc](https://github.com/HajDEO/nhl24pc) by HajDEO inside, version 0.9.5.3: his v0.9.5 (commit `035d65c`) with our changes and B5nny's online play. Both are under the [GPL 2.0](LICENSE). ICEHOUSE starts the engine as a separate program.

- [`nhl24pc-v0.9.5.3.patch`](nhl24pc-v0.9.5.3.patch): every change we made. On top of v0.9.5 it gives exactly the source we built
- [`CHANGES-ICEHOUSE.md`](CHANGES-ICEHOUSE.md): what they do

The engine in v0.1.0 is 0.9.5.2; its patch is in this folder at the tag [v0.1.0](https://github.com/MatusRiedl/nhl24-pc-icehouse/tree/v0.1.0/engine).

To build it yourself, in the project folder:

```powershell
git -c core.longpaths=true -c core.autocrlf=false clone --branch v0.9.5 https://github.com/HajDEO/nhl24pc.git engine-build\src-dlss
```

```powershell
git -C engine-build\src-dlss apply --index ..\..\engine\nhl24pc-v0.9.5.3.patch
```

```powershell
powershell -ExecutionPolicy Bypass -File packaging\build_engine.ps1 -Revision .3 -Src src-dlss -Out out-dlss
```

The last step also gets the libraries' source. The FFmpeg in it is [shadPS4's ready-made build](https://github.com/shadps4-emu/ext-ffmpeg-core).
