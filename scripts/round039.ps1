# SPDX-License-Identifier: MPL-2.0
# Keep the frozen campaign launcher intact. Cross-check its sealed output.
param(
 [ValidateSet('Smoke','Standard','Comprehensive','Extended')]
 [string]$Profile='Smoke'
)
$ErrorActionPreference='Stop'
& "$PSScriptRoot\i66.ps1" -Mode Resume -Profile $Profile
$repo=Split-Path -Parent $PSScriptRoot
& "$repo\target\m4-env\Scripts\python.exe" "$repo\experiments\audit_i66.py" $Profile
if ($LASTEXITCODE) {throw 'Secondary inheritance audit failed. Preserve all evidence.'}
