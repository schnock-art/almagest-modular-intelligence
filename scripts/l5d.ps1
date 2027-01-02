# SPDX-License-Identifier: MPL-2.0
param(
 [ValidateSet('Develop','Preflight','Resume','Audit','Analyze','Smoke','Standard','Comprehensive','Studio','Gallery')]
 [string]$Mode='Preflight',
 [ValidateSet('Smoke','Standard','Comprehensive')][string]$Profile='Smoke'
)
$ErrorActionPreference='Stop'
if ($Mode -in 'Smoke','Standard','Comprehensive') {$Profile=$Mode; $Mode='Resume'}
$repo=Split-Path -Parent $PSScriptRoot
$python="$repo\target\m4-env\Scripts\python.exe"
Push-Location $repo
try {
 if ($Mode -eq 'Studio') {
   & $python experiments/l5d.py
 } elseif ($Mode -eq 'Gallery') {
   & $python -c "import sys; sys.path.insert(0,'experiments'); from l5d_gallery import gallery; from pathlib import Path; Path('target/XXXV.html').write_text(gallery(),encoding='utf8')"
 } else {
   & $python experiments/l5d_run.py $Mode $Profile
 }
 if ($LASTEXITCODE) {throw "L5D $Mode failed"}
} finally {Pop-Location}
