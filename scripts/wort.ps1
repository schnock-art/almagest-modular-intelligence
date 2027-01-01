# SPDX-License-Identifier: MPL-2.0
param(
 [ValidateSet('Preflight','Develop','Train','Freeze','Evaluate','Replay','Audit','Analyze','Gallery','Status','Smoke','Study','Resume')]
 [string]$Mode='Preflight',
 [ValidateSet('Smoke','Study')][string]$Profile='Smoke',
 [string]$Root=(Join-Path $env:LOCALAPPDATA 'Almagest\Wort-1')
)
$ErrorActionPreference='Stop'
if ($Mode -in 'Smoke','Study') {$Profile=$Mode}
$repo=Split-Path -Parent $PSScriptRoot
& "$repo\target\m4-env\Scripts\python.exe" "$repo\experiments\wort_run.py" $Mode $Profile $Root
if ($LASTEXITCODE) {throw "Wort $Mode failed ($LASTEXITCODE)"}
