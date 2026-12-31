# Run the gate 2 checks on the CSV files, and on the loaded raw tables with -Db.
param(
    [ValidateSet("ci", "dev", "bench")][string]$DataProfile = "ci",
    [switch]$Db
)
. "$PSScriptRoot\_common.ps1"
Assert-Venv
$a = @("verify", "--profile", $DataProfile)
if ($Db) { $a += "--db" }
Invoke-Gen $a
