# SPDX-License-Identifier: MPL-2.0
param([Parameter(Mandatory)][string]$Mode,[string]$Profile='Smoke',
[string]$Directory="$env:LOCALAPPDATA/Almagest/Exam31",
[string]$Source="$env:LOCALAPPDATA/Almagest/AMIxandria/B21",
[string]$Panel,[string]$Model='gemma3:4b',[string[]]$Arms,
[string]$Department='all',[int]$MaxCalls=500,[int]$MaxSeconds=3600,
[int]$MaxMB=1000,[int]$Checkpoint=50,[switch]$Offline,[switch]$Status,[switch]$Resume,[switch]$DryRun)
$project=Split-Path -Parent $PSScriptRoot
$options=@('--mode',$Mode,'--profile',$Profile,'--directory',$Directory,'--source',$Source,
'--model',$Model,'--department',$Department,'--calls',$MaxCalls,'--seconds',$MaxSeconds,'--mb',$MaxMB,'--checkpoint',$Checkpoint)
if ($Panel) {$options+=@('--panel',$Panel)}
if ($Arms) {$options+=@('--arms',($Arms -join ','))}
if ($DryRun) {$options+='--dry'}
if ($Status) {$options+='--status'}
if ($Resume) {$options+='--resume'}
if ($Offline) {$options+='--offline'}
& "$project/target/m4-env/Scripts/python.exe" "$project/experiments/exam31.py" @options
if ($LASTEXITCODE) {throw 'Examination stopped. Inspect the diagnostic.'}
