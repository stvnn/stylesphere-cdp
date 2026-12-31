# Apply the raw DDL and COPY the CSV files into the warehouse (role: writer).
# Needs the warehouse running and WAREHOUSE_* values in .env (see .env.example).
param([ValidateSet("ci", "dev", "bench")][string]$DataProfile = "ci")
. "$PSScriptRoot\_common.ps1"
Assert-Venv
Invoke-Gen @("load", "--profile", $DataProfile)
