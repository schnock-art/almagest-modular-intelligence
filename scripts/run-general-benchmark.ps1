# SPDX-License-Identifier: MPL-2.0
param([ValidateSet('Smoke','Standard','Comprehensive')][string]$Profile='Smoke',
[string]$Snapshot='AMI-Baseline-01',[string]$Directory="$env:LOCALAPPDATA/Almagest/Exam",
[int]$Seed=5523,[ValidateRange(0.001,72)][double]$MaxHours=8,
[switch]$Supplement,[switch]$Resume,[switch]$DryRun,[switch]$Analyze,[switch]$Status)
$project=Split-Path -Parent $PSScriptRoot
$options=@('--profile',$Profile,'--snapshot',$Snapshot,'--directory',$Directory,'--seed',$Seed,'--hours',$MaxHours)
foreach ($flag in 'Resume','DryRun','Analyze','Status') {
 if ((Get-Variable $flag -ValueOnly)) {
   if ($flag -eq 'DryRun') {$options += '--dry'} else {$options += "--$($flag.ToLowerInvariant())"}
 }
}
& "$project/target/m4-env/Scripts/python.exe" "$project/experiments/b3_exam.py" @options
if ($LASTEXITCODE) { throw 'Benchmark did not complete.' }

if ($Supplement -and !$Status -and !$DryRun -and !$Analyze) {
    & "$project/target/m4-env/Scripts/python.exe" "$project/experiments/b3_supplement.py" "$Directory/$Snapshot/$Profile"
    if ($LASTEXITCODE) {throw 'Supplement failed.'}
}
if (!$DryRun -and !$Status) {
    & "$project/target/m4-env/Scripts/python.exe" "$project/experiments/b3_hall.py" "$Directory/$Snapshot/$Profile"
    if ($LASTEXITCODE) {throw 'Report failed.'}
}
