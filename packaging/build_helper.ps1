# Builds icehouse-engine.exe, the launcher's link to ICEHOUSE's roster tools, into helper\out.
#   packaging\build_helper.ps1 -IceHouse <ICEHOUSE's launcher folder> [-Dotnet <dotnet.exe>]
# ICEHOUSE's files are copied from that folder into the build and never into the repo.
param([string]$IceHouse, [string]$Dotnet = 'dotnet', [switch]$NewVersion)
$ErrorActionPreference = 'Stop'
$root = Split-Path $PSScriptRoot
if (-not $IceHouse) { $IceHouse = (Get-ChildItem $root -Directory -Filter 'IceHouseLauncher-*' | Sort-Object Name | Select-Object -Last 1).FullName }
if (-not $IceHouse -or -not (Test-Path (Join-Path $IceHouse 'NHL 24 Launcher.dll'))) { throw 'ICEHOUSE''s launcher folder was not found. Pass it with -IceHouse.' }
# The helper reaches into this one version of ICEHOUSE's launcher (names of methods, our corrections in Fixes.cs)
$known = '8DD17F9AF21B142D6A5F59AD37BECAB8AA705317B39D03D11EAEE727178136AC'
if ((Get-FileHash (Join-Path $IceHouse 'NHL 24 Launcher.dll') -Algorithm SHA256).Hash -ne $known -and -not $NewVersion) {
    throw 'This is another version of ICEHOUSE''s launcher than the one the helper was tested with (2026-12-24 v5). Pass -NewVersion to build it anyway, then test every tab on a copy of the game.'
}
$local = Join-Path $root 'engine-build\dotnet\dotnet.exe'
if ($Dotnet -eq 'dotnet' -and (Test-Path $local)) { $Dotnet = $local }
$env:DOTNET_CLI_TELEMETRY_OPTOUT = '1'; $env:DOTNET_NOLOGO = '1'
if (Test-Path (Join-Path $root 'engine-build')) {
    New-Item -ItemType Directory -Force (Join-Path $root 'engine-build\tmp') | Out-Null
    $env:NUGET_PACKAGES = Join-Path $root 'engine-build\nuget'
    $env:TEMP = $env:TMP = Join-Path $root 'engine-build\tmp'
}
& $Dotnet publish (Join-Path $root 'helper\icehouse-engine.csproj') -c Release -o (Join-Path $root 'helper\out') -p:SelfContained=true "-p:IceHouseDir=$IceHouse"
if ($LASTEXITCODE) { throw 'The helper was not built.' }
