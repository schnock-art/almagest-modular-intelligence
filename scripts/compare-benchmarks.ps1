# SPDX-License-Identifier: MPL-2.0
param([Parameter(Mandatory)][string]$Reference,[Parameter(Mandatory)][string]$Candidate,
[string]$Directory="$env:LOCALAPPDATA/Almagest/Exam",[string]$Profile='Standard')
$project=Split-Path -Parent $PSScriptRoot
& "$project/target/m4-env/Scripts/python.exe" "$project/experiments/b3_compare.py" "$Directory/$Reference/$Profile" "$Directory/$Candidate/$Profile" "$Directory/$Candidate/$Profile/comparison-manifest.json"
if ($LASTEXITCODE) { throw 'Snapshots could not be compared.' }
& "$project/target/m4-env/Scripts/python.exe" "$project/experiments/b3_hall.py" "$Directory/$Candidate/$Profile"
if ($LASTEXITCODE) {throw 'Report failed.'}
