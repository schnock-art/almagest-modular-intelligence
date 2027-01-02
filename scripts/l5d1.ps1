# SPDX-License-Identifier: MPL-2.0
param(
 [ValidateSet('Inventory','Challenges','Preflight','Develop','Train','Select','Lock','Primary','Confirmation','Audit','Analyze','Resume','Smoke','Standard','Comprehensive','Extended','Gallery','Studio')]
 [string]$Mode='Preflight',
 [ValidateSet('Smoke','Standard','Comprehensive','Extended')][string]$Profile='Smoke'
)
$ErrorActionPreference='Stop'
if ($Mode -in 'Smoke','Standard','Comprehensive','Extended') {$Profile=$Mode; $Mode='Resume'}
$repo=Split-Path -Parent $PSScriptRoot
$python="$repo\target\m4-env\Scripts\python.exe"
Push-Location $repo
try {
 if ($Mode -in 'Gallery','Studio') {
   & $python experiments/l5d1_gallery.py $Mode
 } else {
   & $python experiments/run_round041.py $Mode $Profile
 }
 if ($LASTEXITCODE) {throw "L5D.1 $Mode failed"}
} finally {Pop-Location}
