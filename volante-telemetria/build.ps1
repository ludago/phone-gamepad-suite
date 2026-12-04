param(
    [switch]$SkipTests,
    [switch]$SkipInstaller
)

$ErrorActionPreference = "Stop"
Set-Location -Path $PSScriptRoot

$python = Join-Path $PSScriptRoot ".venv\Scripts\python.exe"
if (-not (Test-Path $python)) {
    Write-Host "Creando entorno virtual..."
    $basePython = $null
    foreach ($candidate in @(
        "$env:LOCALAPPDATA\Programs\Python\Python312\python.exe",
        "${env:ProgramFiles}\Python312\python.exe",
        "py"
    )) {
        $cmd = Get-Command $candidate -ErrorAction SilentlyContinue
        if ($cmd) { $basePython = $cmd.Source; break }
    }
    if (-not $basePython) { throw "No se encontró Python 3.12" }
    & $basePython -m venv .venv
    & $python -m pip install --upgrade pip
    & $python -m pip install -r requirements-dev.txt
}

if (-not $SkipTests) {
    Write-Host "Ejecutando tests..."
    & $python -m pytest -q
    if ($LASTEXITCODE -ne 0) { throw "Los tests fallaron" }
}

Write-Host "Generando icono..."
& $python tools\make_icon.py

Write-Host "Compilando VolanteTelemetria.exe..."
& $python -m PyInstaller `
    --noconfirm `
    --clean `
    --onefile `
    --windowed `
    --name VolanteTelemetria `
    --icon assets\icon.ico `
    --add-data "web;web" `
    --add-binary ".venv\Lib\site-packages\vgamepad\win\vigem\client\x64\ViGEmClient.dll;vgamepad\win\vigem\client\x64" `
    --add-binary ".venv\Lib\site-packages\vgamepad\win\vigem\client\x86\ViGEmClient.dll;vgamepad\win\vigem\client\x86" `
    --hidden-import aiohttp `
    --hidden-import vgamepad `
    --hidden-import pystray `
    --hidden-import cryptography `
    run.py
if ($LASTEXITCODE -ne 0) { throw "PyInstaller falló" }

if ($SkipInstaller) {
    Write-Host "Listo: dist\VolanteTelemetria.exe"
    exit 0
}

$installerDir = Join-Path $PSScriptRoot "installer"
New-Item -ItemType Directory -Force -Path $installerDir | Out-Null
$vigem = Join-Path $installerDir "ViGEmBus_1.22.0_x64_x86_arm64.exe"
if (-not (Test-Path $vigem)) {
    Write-Host "Descargando ViGEmBus..."
    Invoke-WebRequest `
        -Uri "https://github.com/nefarius/ViGEmBus/releases/download/v1.22.0/ViGEmBus_1.22.0_x64_x86_arm64.exe" `
        -OutFile $vigem
}

$iscc = $null
foreach ($candidate in @(
    "$env:LOCALAPPDATA\Programs\Inno Setup 6\ISCC.exe",
    "${env:ProgramFiles(x86)}\Inno Setup 6\ISCC.exe",
    "${env:ProgramFiles(x86)}\Inno Setup 7\ISCC.exe",
    "$env:ProgramFiles\Inno Setup 6\ISCC.exe",
    "$env:ProgramFiles\Inno Setup 7\ISCC.exe"
)) {
    if (Test-Path $candidate) { $iscc = $candidate; break }
}
if (-not $iscc) { throw "No se encontró Inno Setup (ISCC.exe)" }

Write-Host "Compilando instalador..."
& $iscc installer.iss
if ($LASTEXITCODE -ne 0) { throw "Inno Setup falló" }

Write-Host "Listo:"
Write-Host "  dist\VolanteTelemetria.exe"
Get-ChildItem -Path (Join-Path $PSScriptRoot "Output") -Filter "*.exe" -ErrorAction SilentlyContinue |
    ForEach-Object { Write-Host "  $($_.FullName)" }
