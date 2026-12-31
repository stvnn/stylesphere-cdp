# Full gate 2 run. Output is also saved to data/out/gate2-evidence.txt (not tracked by Git).
# Paste the output, without secrets, to get the verdict.
#   powershell -ExecutionPolicy Bypass -File scripts/phase2/gate2.ps1
#   powershell -ExecutionPolicy Bypass -File scripts/phase2/gate2.ps1 -Load dev
param(
    [string]$Profiles = "ci,dev,bench",
    [string]$Load = ""      # profile to load into the warehouse and check there, empty to skip
)
. "$PSScriptRoot\_common.ps1"
$ErrorActionPreference = "Continue"   # native stderr lines must not stop the script; exit codes are checked below
Assert-Venv
New-Item -ItemType Directory -Force -Path "data\out" | Out-Null
$log = "data\out\gate2-evidence.txt"
& {
    Write-Output "== Unit tests"
    & $Py -m pytest -q ingestion
    if ($LASTEXITCODE -ne 0) { throw "pytest failed" }
    Write-Output "== DDL in sync with schema.py"
    & $Py -m stylesphere_gen ddl --check
    if ($LASTEXITCODE -ne 0) { throw "raw_schema.sql is out of sync" }
    Write-Output "== Gate 2 (two runs per profile, checks)"
    $a = @("gate", "--profiles", $Profiles)
    if ($Load -ne "") { $a += @("--load", $Load) }
    & $Py -m stylesphere_gen @a
    if ($LASTEXITCODE -ne 0) { throw "gate 2 failed" }
} 2>&1 | Tee-Object -FilePath $log
Write-Host "Evidence saved to $log"
