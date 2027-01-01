# SPDX-License-Identifier: MPL-2.0
param(
 [ValidateSet('Environment','Preflight','Inventory','Generate','Verify','Develop','Screen','Train','Evaluate','Teacher','Audit','Analyze','Status','Smoke','Demo')]
 [string]$Mode='Preflight',
 [ValidateSet('Smoke','Standard','Comprehensive')][string]$Profile='Smoke',
 [string]$Root=(Join-Path $env:LOCALAPPDATA 'Almagest\L5-1'),
 [int]$RamMiB=1024,[int]$DiskMiB=512
)
$ErrorActionPreference='Stop'
$repo=Split-Path -Parent $PSScriptRoot
& "$repo\target\m4-env\Scripts\python.exe" "$repo\experiments\l5.py" $Mode $Profile $Root $RamMiB $DiskMiB
if ($LASTEXITCODE) { throw "L5 $Mode failed ($LASTEXITCODE)" }
