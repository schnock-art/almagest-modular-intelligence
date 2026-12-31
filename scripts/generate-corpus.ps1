# SPDX-License-Identifier: MPL-2.0
[CmdletBinding()]
param(
    [ValidateRange(0.001,24)][double]$Hours,
    [ValidateRange(1,500000)][int]$MaxExamples,
    [ValidateRange(0.01,100)][double]$MaxStorageGB,
    [string]$CorpusDirectory = (Join-Path $env:LOCALAPPDATA 'Almagest\AMIxandria\B21'),
    [ValidateSet('small','large')][string[]]$Models,
    [ValidateRange(1,4)][int]$BatchSize,
    [ValidateRange(1,2000000000)][int]$Seed,
    [string[]]$Families,
    [ValidateRange(1,5000)][int]$CheckpointInterval,
    [switch]$Resume,
    [switch]$Offline,
    [switch]$Analyze,
    [switch]$DryRun,
    [switch]$Status,
    [switch]$Pause
)
$ErrorActionPreference = 'Stop'
$root = $ExecutionContext.SessionState.Path.GetUnresolvedProviderPathFromPSPath($CorpusDirectory)
if ($Status -or $Pause) {
    if (!(Test-Path -LiteralPath (Join-Path $root 'campaign.json'))) { throw 'No campaign here.' }
    if ($Pause) {
        [IO.File]::WriteAllText((Join-Path $root 'pause.request'), 'pause')
        Write-Output 'Pause requested. Keep the generation terminal open through the next checkpoint.'
    } else {
        Get-Content -Raw -LiteralPath (Join-Path $root 'progress.json')
    }
    return
}
$project = Split-Path -Parent $PSScriptRoot
$python = Join-Path $project 'target\m4-env\Scripts\python.exe'
if (!(Test-Path -LiteralPath $python)) { throw 'The existing M4 environment is required.' }
$options = @('-u',(Join-Path $project 'experiments\b21_run.py'),'--root',$root)
if ($Hours) { $options += @('--seconds',[string][math]::Floor(3600*$Hours)) }
if ($MaxExamples) { $options += @('--maximum',[string]$MaxExamples) }
if ($MaxStorageGB) { $options += @('--storage',[string][long]($MaxStorageGB*1000000000)) }
if ($Models) { $options += @('--models',($Models -join ',')) }
if ($BatchSize) { $options += @('--batch',[string]$BatchSize) }
if ($Families) { $options += @('--families',($Families -join ',')) }
if ($Seed) { $options += @('--seed',[string]$Seed) }
if ($CheckpointInterval) { $options += @('--checkpoint',[string]$CheckpointInterval) }
if ($Resume) { $options += '--resume' }
if ($Offline -or $Analyze) { $options += '--offline' }
if ($DryRun) { $options += '--dry' }
Write-Output 'Library of AMIxandria | private corpus preparation'
& $python @options
if ($LASTEXITCODE -ne 0) { throw "Corpus command failed ($LASTEXITCODE). No automatic restart." }
