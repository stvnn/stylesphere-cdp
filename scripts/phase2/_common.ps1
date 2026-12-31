# Shared setup for the phase 2 scripts. Dot-source it: . "$PSScriptRoot\_common.ps1"
$ErrorActionPreference = "Stop"
$env:PYTHONUTF8 = "1"
$RepoRoot = Split-Path -Parent (Split-Path -Parent $PSScriptRoot)
Set-Location $RepoRoot
$Py = Join-Path $RepoRoot ".venv\Scripts\python.exe"

function Assert-Venv {
    if (-not (Test-Path $Py)) {
        throw "Virtual environment not found. Run: powershell -ExecutionPolicy Bypass -File scripts/phase2/setup.ps1"
    }
}

function Invoke-Gen {
    param([string[]]$GenArgs)
    & $Py -m stylesphere_gen @GenArgs
    if ($LASTEXITCODE -ne 0) { throw "stylesphere_gen failed with exit code $LASTEXITCODE" }
}
