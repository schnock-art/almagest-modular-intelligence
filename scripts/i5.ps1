param(
 [ValidateSet("Preflight","DryRun","Run","Resume","Status","Audit","Analyze")][string]$Mode="DryRun",
 [ValidateSet("Smoke","Pilot","Standard","Comprehensive")][string]$Profile="Smoke",
 [string]$Folder=(Join-Path $env:LOCALAPPDATA "Almagest\I5-1"),
 [int]$Minutes=60,
 [int]$MiB=2048
)
$ErrorActionPreference="Stop"
Push-Location (Join-Path $PSScriptRoot "..")
try {
    $python="target/m4-env/Scripts/python.exe"
    if (!(Test-Path $python)) { throw "Missing M4 Python environment" }
    if ($Mode -in "Run","DryRun","Preflight") {
        cargo build --offline --locked --release --bin a45 --bin i5
        if ($LASTEXITCODE) { throw "I5 build failed" }
    }
    & $python experiments/i5.py $Mode $Profile $Folder $Minutes $MiB
    if ($LASTEXITCODE) { throw "I5 $Mode failed" }
} finally { Pop-Location }
