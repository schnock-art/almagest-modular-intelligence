# SPDX-License-Identifier: MPL-2.0
param([ValidateSet('Calibration','AuditSample','Representative','Broader')][string]$Mode='Calibration',
[string]$Directory="$env:LOCALAPPDATA/Almagest/SemanticReview",[string]$CorpusDirectory="$env:LOCALAPPDATA/Almagest/AMIxandria/B21",
[string]$Model='gemma3:4b',[ValidateRange(0.001,72)][double]$MaxHours=1,
[ValidateRange(0,500000)][int]$MaxCalls=500,[ValidateRange(0.001,100)][double]$MaxStorageGB=1,
[string]$Holdout,[int]$Seed=5522,[switch]$Resume,[switch]$DryRun,[switch]$Status,[switch]$Offline)
$project=Split-Path -Parent $PSScriptRoot
$options=@('--mode',$Mode,'--directory',$Directory,'--source',$CorpusDirectory,'--model',$Model,'--hours',$MaxHours,'--calls',$MaxCalls,'--gb',$MaxStorageGB,'--seed',$Seed)
if ($Holdout) { $options += @("--holdout",$Holdout) }
foreach ($flag in 'Resume','DryRun','Status','Offline') {
 if ((Get-Variable $flag -ValueOnly)) {
   if ($flag -eq 'DryRun') {$options += '--dry'} else {$options += "--$($flag.ToLowerInvariant())"}
 }
}
& "$project/target/m4-env/Scripts/python.exe" "$project/experiments/b22_review.py" @options
if ($LASTEXITCODE) {throw 'Review stopped. Inspect the local diagnostic.'}

