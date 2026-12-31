# SPDX-License-Identifier: MPL-2.0
[CmdletBinding()]
param(
    [Parameter(Mandatory=$true)]
    [ValidateSet('massive','tm1','sgd','tm4','gsm8k')]
    [string[]]$Collections,
    [string]$Directory = (Join-Path $env:LOCALAPPDATA 'Almagest\ExternalLanguage'),
    [ValidateSet('train','dev','test','unassigned')][string]$Split = 'train',
    [ValidateRange(0,1000000)][int]$Groups = 0,
    [int]$Seed = 5522,
    [switch]$Offline,
    [switch]$DryRun
)
$project = Split-Path -Parent $PSScriptRoot
$python = Join-Path $project 'target\m4-env\Scripts\python.exe'
$options = @('-u',(Join-Path $project 'experiments\external_language.py'),'--root',$Directory,'--split',$Split.ToLowerInvariant(),'--groups',$Groups,'--seed',$Seed)
if ($DryRun) { $options += '--dry' }
if ($Offline) { $options += '--offline' }
& $python @options @Collections
if ($LASTEXITCODE -ne 0) { throw 'External import incomplete. Verified files remain available for restart.' }
