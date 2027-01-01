# SPDX-License-Identifier: MPL-2.0
param(
 [ValidateSet('Preflight','Status','Resume','Audit','Analyze','Gallery','History','Inspect','Smoke','Standard','Comprehensive')]
 [string]$Mode='Preflight',
 [ValidateSet('Smoke','Standard','Comprehensive')][string]$Profile='Smoke'
)
$ErrorActionPreference='Stop'
if ($Mode -in 'Smoke','Standard','Comprehensive') {$Profile=$Mode; $Mode='Resume'}
$repo=Split-Path -Parent $PSScriptRoot
$python="$repo\target\m4-env\Scripts\python.exe"
if (!(Test-Path -LiteralPath $python)) {throw 'M4 Python missing'}
Push-Location $repo
try {
 if ($Mode -in 'Resume','Preflight','Gallery','Inspect') {
    cargo build --offline --locked --release --example investigate
    if ($LASTEXITCODE) {throw 'Release build failed'}
 }
 & $python "$repo\experiments\i6_run.py" $Mode $Profile
 if ($LASTEXITCODE) {throw "I6 $Mode stopped. Preserve the campaign."}
} finally {Pop-Location}