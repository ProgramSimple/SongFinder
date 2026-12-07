# Build the Song Finder Windows installer (dist\SongFinder-Setup-<version>.exe).
# Needs: Windows 10/11 x64, Python 3.10+ (python.org or `winget install Python.Python.3.12`)
#        and Inno Setup 6.3+ (`winget install JRSoftware.InnoSetup`).
# Run from any folder:  powershell -ExecutionPolicy Bypass -File packaging\windows\build.ps1
$ErrorActionPreference = "Stop"
$Root = (Resolve-Path (Join-Path $PSScriptRoot "..\..")).Path
Set-Location $Root

function Invoke-Checked([string]$Exe, [string[]]$Arguments) {
    & $Exe @Arguments
    if ($LASTEXITCODE -ne 0) { throw "$Exe failed with exit code $LASTEXITCODE" }
}

# Python: the one actions/setup-python installed (CI), else the py launcher, else python on PATH.
if ($env:pythonLocation) { $BasePython = @("$env:pythonLocation\python.exe") }
elseif (Get-Command py -ErrorAction SilentlyContinue) { $BasePython = @("py", "-3") }
else { $BasePython = @("python") }
$Venv = Join-Path $Root "build\venv-win"
if (-not (Test-Path "$Venv\Scripts\python.exe")) {
    Invoke-Checked $BasePython[0] (@($BasePython | Select-Object -Skip 1) + @("-m", "venv", $Venv))
}
$VPy = "$Venv\Scripts\python.exe"
Invoke-Checked $VPy @("-m", "pip", "install", "--quiet", "--upgrade", "pip")
Invoke-Checked $VPy @("-m", "pip", "install", "--quiet", ".[build]")

$env:QT_QPA_PLATFORM = "offscreen"
Invoke-Checked $VPy @("packaging\make_icons.py", "build\icons")
Invoke-Checked "$Venv\Scripts\pyinstaller.exe" @("--noconfirm", "--log-level", "WARN", "--distpath", "build\dist", "--workpath", "build\pyi", "packaging\songfinder.spec")

# The bundle must start: load every screen offscreen.
$smoke = Start-Process -FilePath "build\dist\songfinder\songfinder.exe" -ArgumentList "--smoke-test" -Wait -PassThru
if ($smoke.ExitCode -ne 0) { throw "Smoke test of the bundled app failed (exit code $($smoke.ExitCode))" }
Remove-Item Env:\QT_QPA_PLATFORM

$Version = (Select-String -Path "pyproject.toml" -Pattern '^version\s*=\s*"([^"]+)"').Matches[0].Groups[1].Value
$Iscc = (Get-Command iscc -ErrorAction SilentlyContinue)
$IsccPath = if ($Iscc) { $Iscc.Source } else { Join-Path ${env:ProgramFiles(x86)} "Inno Setup 6\ISCC.exe" }
if (-not (Test-Path $IsccPath)) { throw "Inno Setup 6 not found. Install it with: winget install JRSoftware.InnoSetup" }

Invoke-Checked $IsccPath @(
    "/Qp",
    "/DAppVersion=$Version",
    "/DSourceDir=$Root\build\dist\songfinder",
    "/DIconFile=$Root\build\icons\songfinder.ico",
    "/DOutputDir=$Root\dist",
    "packaging\windows\songfinder.iss"
)
Write-Host "Installer written to $Root\dist\SongFinder-Setup-$Version.exe"
