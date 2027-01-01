# SPDX-License-Identifier: MPL-2.0
param(
 [ValidateSet('Preflight','DryRun','Develop','Train','Freeze','Evaluate','Audit','Analyze','Gallery','Status','Smoke','Resume')]
 [string]$Mode='Preflight',
 [ValidateSet('Smoke','Study')][string]$Profile='Smoke',
 [string]$Root=(Join-Path $env:LOCALAPPDATA 'Almagest\L5C-1')
)
$ErrorActionPreference='Stop'
$repo=Split-Path -Parent $PSScriptRoot
& "$repo\target\m4-env\Scripts\python.exe" "$repo\experiments\iris_run.py" $Mode $Profile $Root
if ($LASTEXITCODE) {throw "L5C $Mode failed ($LASTEXITCODE)"}
