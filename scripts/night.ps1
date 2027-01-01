# SPDX-License-Identifier: MPL-2.0
param(
 [ValidateSet('Preflight','Resume','Audit','Analyze','Status','Gallery','History','Smoke','Standard','Comprehensive')]
 [string]$Mode='Preflight',
 [ValidateSet('Smoke','Standard','Comprehensive')][string]$Profile='Smoke'
)
$ErrorActionPreference='Stop'
if ($Mode -in 'Smoke','Standard','Comprehensive') {$Profile=$Mode; $Mode='Resume'}
$repo=Split-Path -Parent $PSScriptRoot
$python="$repo\target\m4-env\Scripts\python.exe"
if (!(Test-Path -LiteralPath $python)) { throw 'M4 environment missing' }
& $python "$repo\experiments\night_run.py" $Mode $Profile
if ($LASTEXITCODE) {throw "Night $Mode stopped. Preserve all blocks and inspect the error above."}

