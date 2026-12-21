$ErrorActionPreference = 'Stop'
Set-Location (Split-Path $PSScriptRoot -Parent)
if (!(Test-Path '.venv\Scripts\python.exe')) {
    py -3.11 -m venv .venv
    if ($LASTEXITCODE -ne 0) { throw 'Python environment creation failed.' }
}
$python = '.\.venv\Scripts\python.exe'
& $python -m pip install -r requirements.txt 'pyinstaller>=6,<7'
if ($LASTEXITCODE -ne 0) { throw 'Dependency installation failed.' }
& $python -m PyInstaller --noconfirm RealCricket.spec
if ($LASTEXITCODE -ne 0) { throw 'Windows packaging failed.' }
Write-Output 'Built dist\RealCricket\RealCricket.exe'
