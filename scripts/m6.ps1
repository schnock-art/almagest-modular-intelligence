param(
 [ValidateSet("DryRun","Run","Resume","Status","Audit","Analyze")][string]$Mode="DryRun",
 [ValidateSet("Smoke","Pilot","Standard","Comprehensive")][string]$Profile="Smoke",
 [string]$Folder=(Join-Path $env:LOCALAPPDATA "Almagest\M6-1"),
 [int]$Minutes=60,
 [int]$MiB=1024
)
$ErrorActionPreference="Stop"
Push-Location (Join-Path $PSScriptRoot "..")
try {
    $python="target/m4-env/Scripts/python.exe"
    if (!(Test-Path $python)) { throw "Missing M4 Python environment" }
    if ($Mode -in "Run","DryRun") {
        cargo build --locked --release --bin m6
        if ($LASTEXITCODE) { throw "M6 build failed" }
    }
    & $python experiments/m6.py $Mode $Profile $Folder $Minutes $MiB
    if ($LASTEXITCODE) { throw "M6 $Mode failed" }
} finally { Pop-Location }
