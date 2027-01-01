# SPDX-License-Identifier: MPL-2.0
param(
 [ValidateSet('Preflight','Resume','Status','Audit','Analyze','Smoke','Standard','Comprehensive','Extended')]
 [string]$Mode='Preflight',
 [ValidateSet('Smoke','Standard','Comprehensive','Extended')][string]$Profile='Smoke'
)
$ErrorActionPreference='Stop'
if ($Mode -in 'Smoke','Standard','Comprehensive','Extended') {$Profile=$Mode; $Mode='Resume'}
$repo=Split-Path -Parent $PSScriptRoot
$python="$repo\target\m4-env\Scripts\python.exe"
if (!(Test-Path -LiteralPath $python)) {throw 'M4 Python missing'}
Push-Location $repo
try {
 if ($Mode -in 'Preflight','Resume','Audit') {
    cargo build --offline --locked --release --example investigate
    if ($LASTEXITCODE) {throw 'Release build failed'}
 }
 & $python "$repo\experiments\i66_run.py" $Mode $Profile
 if ($LASTEXITCODE) {throw "I66 $Mode stopped. Preserve the campaign."}
} finally {Pop-Location}
