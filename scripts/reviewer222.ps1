# SPDX-License-Identifier: MPL-2.0
[CmdletBinding()]
param(
    [ValidateSet('Controls','Blind','DryRun','Run','Offline')]
    [string]$Mode='Controls',
    [string]$Folder=(Join-Path $env:LOCALAPPDATA 'Almagest\B222-1'),
    [string]$Panel, [string[]]$Labels, [int]$Calls=0, [int]$Seconds=900
)
$ErrorActionPreference='Stop'
$repo=Split-Path -Parent $PSScriptRoot
$options=@($Mode,'--root',$Folder,'--calls',$Calls,'--seconds',$Seconds)
if ($Panel) { $options+=@('--panel',$Panel) }
if ($Labels) { $options+='--labels'; $options+=$Labels }
& "$repo\target\m4-env\Scripts\python.exe" "$repo\experiments\b222.py" @options
if ($LASTEXITCODE) { throw "B222 $Mode failed ($LASTEXITCODE)" }
