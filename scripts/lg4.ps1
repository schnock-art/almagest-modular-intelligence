# SPDX-License-Identifier: MPL-2.0
param(
 [ValidateSet('Preflight','Resume','Smoke','Study','Overnight','Audit','Analyze','Status','Gallery','External','Fetch')]
 [string]$Mode='Preflight',
 [ValidateSet('Smoke','Study','Overnight')][string]$Profile='Smoke',
 [ValidateRange(1,480)][int]$Minutes=480,
 [ValidateRange(1,16)][int]$RamGiB=4,
 [switch]$WithExternal
)
$ErrorActionPreference='Stop'
if ($Mode -in 'Smoke','Study','Overnight') {$Profile=$Mode; $Mode='Resume'}
$repo=Split-Path -Parent $PSScriptRoot
$python="$repo\target\m4-env\Scripts\python.exe"
& $python "$repo\experiments\lg4_run.py" $Mode $Profile $Minutes $RamGiB
if ($LASTEXITCODE) {throw "LG4 $Mode stopped ($LASTEXITCODE)"}
if ($WithExternal -and $Mode -eq 'Resume') {
 & $python "$repo\experiments\lg4_run.py" External $Profile $Minutes $RamGiB
 if ($LASTEXITCODE) {throw 'External failed separately'}
}
