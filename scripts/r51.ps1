param(
 [ValidateSet("Preflight","DryRun","Run","Resume","Status","Audit","Analyze")][string]$Mode="DryRun",
 [ValidateSet("Smoke","Pilot","Standard","Comprehensive")][string]$Profile="Smoke",
 [string]$Folder=(Join-Path $env:LOCALAPPDATA "Almagest\R51-1"),
 [int]$Minutes=60,
 [int]$MiB=2048
)
$ErrorActionPreference="Stop"
Push-Location (Join-Path $PSScriptRoot "..")
try {
    $python="target/m4-env/Scripts/python.exe"
    if (!(Test-Path $python)) { throw "Missing M4 Python environment" }
    if ($Mode -in "Run","DryRun","Preflight") {
        cargo build --offline --locked --release --bin r51
        if ($LASTEXITCODE) { throw "R5.1 build failed" }
    }
    & $python experiments/r51.py $Mode $Profile $Folder $Minutes $MiB
    if ($LASTEXITCODE) { throw "R5.1 $Mode failed" }
} finally { Pop-Location }
