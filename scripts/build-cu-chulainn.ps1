[CmdletBinding()]
param([switch]$SkipExport, [int]$TimeoutMinutes = 20,
    [string]$HurleyBackup35, [string]$HurleyRepeat, [string]$HurleyRepeatSHA256,
    [string]$BaselineCapture)

Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'
$repo = (Resolve-Path (Join-Path $PSScriptRoot '..')).Path
$python = Join-Path $repo '.venv\Scripts\python.exe'
if ($env:BLITZ_HEAVY_LOCK_HELD -ne '1') {
    $currentPowerShell = (Get-Process -Id $PID).Path
    $forwarded = @('-TimeoutMinutes', [string]$TimeoutMinutes)
    if ($SkipExport) { $forwarded += '-SkipExport' }
    if ($HurleyBackup35) { $forwarded += @('-HurleyBackup35', $HurleyBackup35) }
    if ($HurleyRepeat) { $forwarded += @('-HurleyRepeat', $HurleyRepeat) }
    if ($HurleyRepeatSHA256) { $forwarded += @('-HurleyRepeatSHA256', $HurleyRepeatSHA256) }
    if ($BaselineCapture) { $forwarded += @('-BaselineCapture', $BaselineCapture) }
    & $python -u (Join-Path $repo 'scripts/heavy_resource.py') --task 'Cu Chulainn signature export and scoped capture' --timeout ($TimeoutMinutes * 60) -- $currentPowerShell -NoProfile -ExecutionPolicy Bypass -File $PSCommandPath @forwarded
    exit $LASTEXITCODE
}
Push-Location $repo
try {
    $forwarded = @()
    if ($SkipExport) { $forwarded += '--skip-export' }
    if ($HurleyBackup35) { $forwarded += @('--hurley-backup35', $HurleyBackup35) }
    if ($HurleyRepeat) { $forwarded += @('--hurley-repeat', $HurleyRepeat) }
    if ($HurleyRepeatSHA256) { $forwarded += @('--hurley-repeat-sha256', $HurleyRepeatSHA256) }
    if ($BaselineCapture) { $forwarded += @('--baseline-capture', $BaselineCapture) }
    & $python -u (Join-Path $repo 'scripts/cu_chulainn/build.py') @forwarded
    exit $LASTEXITCODE
} finally { Pop-Location }
