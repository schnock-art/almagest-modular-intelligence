# SPDX-License-Identifier: MPL-2.0
param(
 [ValidateSet('Review','Preflight','Regression','Generate','Verify','Develop','Screen','Train','Evaluate','Audit','Analyze','Gallery','Status','Resume','Smoke')]
 [string]$Mode='Preflight',
 [ValidateSet('Smoke','Study')][string]$Profile='Smoke',
 [string]$Root=(Join-Path $env:LOCALAPPDATA 'Almagest\L5B1-1'),
 [string]$History=(Join-Path $env:LOCALAPPDATA 'Almagest\L5-1')
)
$ErrorActionPreference='Stop'
$repo=Split-Path -Parent $PSScriptRoot
& "$repo\target\m4-env\Scripts\python.exe" "$repo\experiments\rose_run.py" $Mode $Profile $Root $History
if ($LASTEXITCODE) {throw "L5B.1 $Mode failed ($LASTEXITCODE)"}
