# Write one CSV per table into data/out/<profile>/ (ignored by Git).
# Example: powershell -ExecutionPolicy Bypass -File scripts/phase2/generate.ps1 -DataProfile dev
param(
    [ValidateSet("ci", "dev", "bench")][string]$DataProfile = "ci",
    [int]$Seed = 0,         # 0 means the default seed from config/profiles.yml
    [int]$Customers = 0     # 0 means the size of the profile
)
. "$PSScriptRoot\_common.ps1"
Assert-Venv
$a = @("generate", "--profile", $DataProfile)
if ($Seed -ne 0) { $a += @("--seed", $Seed) }
if ($Customers -ne 0) { $a += @("--customers", $Customers) }
Invoke-Gen $a
