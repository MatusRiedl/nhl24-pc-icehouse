# Build nhl24pc (GPL 2.0, by HajDEO) from its public source and zip it the way the launcher expects it, without
# HajDEO's own launcher.exe. Needs Visual Studio 2022 Build Tools with the C++ Clang tools, CMake and Ninja.
#   powershell -ExecutionPolicy Bypass -File packaging\build_engine.ps1 [-Version 0.9.5] [-Revision .1 -Src src-dlss -Out out-dlss]
param([string]$Version = '0.9.5', [string]$Revision = '', [int]$Jobs = 12, [string]$Src = 'src', [string]$Out = 'out-clean')
$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $PSScriptRoot
$work = Join-Path $root 'engine-build'
$src = Join-Path $work $Src
$build = Join-Path $work $Out
New-Item -ItemType Directory -Force (Join-Path $work 'tmp') | Out-Null
$env:TEMP = $env:TMP = Join-Path $work 'tmp'
if (-not (Test-Path $src)) {
    git -c core.longpaths=true clone -q --depth 1 --branch "v$Version" https://github.com/HajDEO/nhl24pc.git $src
    if ($LASTEXITCODE -ne 0) { throw 'could not get the source' }
}
git -C $src config core.longpaths true
git -C $src submodule update --init --recursive --depth 1 --jobs 8
if ($LASTEXITCODE -ne 0) { throw "could not get the source's libraries" }
$tag = git -C $src describe --tags --abbrev=0
if ($tag -ne "v$Version") { throw "engine-build\src is $tag, not v$Version" }

$vs = & "${env:ProgramFiles(x86)}\Microsoft Visual Studio\Installer\vswhere.exe" -latest -products * -requires Microsoft.VisualStudio.Component.VC.Tools.x86.x64 -property installationPath
if (-not $vs) { throw 'Visual Studio 2022 Build Tools with C++ are not installed' }
& (Join-Path $vs 'Common7\Tools\Launch-VsDevShell.ps1') -Arch amd64 -HostArch amd64 -SkipAutomaticLocation | Out-Null
# The compiler of HajDEO's own Windows build: Visual Studio's clang-cl
$clang = (Join-Path $vs 'VC\Tools\Llvm\x64\bin\clang-cl.exe').Replace('\', '/')
& $clang --version | Select-Object -First 1
# __FILE__ would otherwise put this PC's folders into the exe
$map = "/clang:-ffile-prefix-map=$src=nhl24pc /clang:-ffile-prefix-map=$($src.Replace('\', '/'))=nhl24pc /clang:-ffile-prefix-map=$build=build /clang:-ffile-prefix-map=$($build.Replace('\', '/'))=build"
cmake -S $src -B $build -G Ninja -DCMAKE_BUILD_TYPE=Release -DCMAKE_INTERPROCEDURAL_OPTIMIZATION_RELEASE=ON `
    "-DCMAKE_C_COMPILER=$clang" "-DCMAKE_CXX_COMPILER=$clang" "-DCMAKE_C_FLAGS_INIT=$map" "-DCMAKE_CXX_FLAGS_INIT=$map" -DENABLE_DISCORD_RPC=OFF -DENABLE_UPDATER=OFF -DHAVE_ENDIAN_H=0
if ($LASTEXITCODE -ne 0) { throw 'cmake failed' }
cmake --build $build --config Release --parallel $Jobs
if ($LASTEXITCODE -ne 0) { throw 'the build failed' }

$name = "NHL24-PC-v$Version$Revision-icehouse"          # -Revision .1: the first build with changes of ours
$exe = [Text.Encoding]::ASCII.GetString([IO.File]::ReadAllBytes((Join-Path $build 'nhl24.exe')))
if ($exe.IndexOf($root, [StringComparison]::OrdinalIgnoreCase) -ge 0 -or $exe.IndexOf($root.Replace('\', '/'), [StringComparison]::OrdinalIgnoreCase) -ge 0) { throw "nhl24.exe still has this PC's folders in it" }
$out = Join-Path $work "pack\$(Get-Date -Format 'yyyyMMdd-HHmmss')\$name"        # always a new folder: nothing from a test run gets in
New-Item -ItemType Directory -Force $out | Out-Null
Copy-Item -Force (Join-Path $build 'nhl24.exe'), (Join-Path $src 'LICENSE') $out
$bridge = Join-Path $build 'nvngx.dll_dlssnr.dll'          # ours, GPL: it starts DLSS 5's model
if (Test-Path $bridge) { Copy-Item -Force $bridge $out }
$crt = Get-ChildItem (Join-Path $vs 'VC\Redist\MSVC\*\x64\Microsoft.VC143.CRT') -Directory | Sort-Object FullName | Select-Object -Last 1
foreach ($dll in 'msvcp140.dll', 'msvcp140_atomic_wait.dll', 'vcruntime140.dll', 'vcruntime140_1.dll') { Copy-Item -Force (Join-Path $crt.FullName $dll) $out }
Copy-Item -Force -Recurse (Join-Path $src 'release\user') $out                       # HajDEO's settings, keys and patches
$zip = Join-Path $work "$name.zip"
Compress-Archive -Force -Path $out -DestinationPath $zip
Get-FileHash $zip, (Join-Path $out 'nhl24.exe') | Select-Object Hash, Path | Format-List
