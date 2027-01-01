# SPDX-License-Identifier: MPL-2.0
[CmdletBinding()]
param(
    [ValidateSet('Preflight','DryRun','Run','Resume','Status','Audit','Analyze','Trace')]
    [string]$Mode='Preflight',
    [ValidateSet('Smoke','Standard','Comprehensive','Frontier')]
    [string]$Profile='Smoke',
    [string]$Family='all',
    [string]$Folder=(Join-Path $env:LOCALAPPDATA 'Almagest\B32-1'),
    [int]$Cohort=0, [int]$Seconds=3600, [int]$MaxMiB=4096,
    [int]$ReserveMiB=512, [int]$CPUs=1, [int]$Index=0
)
$ErrorActionPreference='Stop'
$repo=Split-Path -Parent $PSScriptRoot
$folderPath=$ExecutionContext.SessionState.Path.GetUnresolvedProviderPathFromPSPath($Folder)
& "$repo\target\m4-env\Scripts\python.exe" "$repo\experiments\b32.py" $Mode $Profile --family $Family --root $folderPath --cohort $Cohort --seconds $Seconds --mib $MaxMiB --reserve $ReserveMiB --cpus $CPUs --index $Index
if ($LASTEXITCODE) { throw "B32 $Mode failed ($LASTEXITCODE)" }
