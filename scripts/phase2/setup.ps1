# Create .venv and install the generator (editable) with its test dependencies.
# Run from anywhere:  powershell -ExecutionPolicy Bypass -File scripts/phase2/setup.ps1
$ErrorActionPreference = "Stop"
$RepoRoot = Split-Path -Parent (Split-Path -Parent $PSScriptRoot)
Set-Location $RepoRoot
if (-not (Test-Path ".venv\Scripts\python.exe")) {
    python -m venv .venv
    if ($LASTEXITCODE -ne 0) { throw "python -m venv failed. Is Python 3.10 or newer installed?" }
}
& .\.venv\Scripts\python.exe -m pip install --upgrade pip
& .\.venv\Scripts\python.exe -m pip install -e "ingestion[dev]"
if ($LASTEXITCODE -ne 0) { throw "pip install failed" }
& .\.venv\Scripts\python.exe -m stylesphere_gen ddl --check
Write-Host "Setup done."
