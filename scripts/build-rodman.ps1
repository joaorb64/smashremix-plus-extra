[CmdletBinding()]
param([switch]$SkipExport,
      [string]$TiltBackup63,
      [string]$TiltRepeat,
      [string]$TiltRepeatSHA256,
      [string]$BaselineCapture,
      [ValidateRange(30,240)][int]$TimeoutMinutes = 120)
$ErrorActionPreference = 'Stop'
$repo = (Resolve-Path (Join-Path $PSScriptRoot '..')).Path
$python = Join-Path $repo '.venv\Scripts\python.exe'
$arguments = @('--task', 'Rodman export and scoped build', '--timeout', [string]($TimeoutMinutes * 60), '--',
               $python, (Join-Path $repo 'scripts\rodman\build.py'))
if ($SkipExport) { $arguments += '--skip-export' }
if ($TiltBackup63) { $arguments += @('--tilt-backup63', $TiltBackup63) }
if ($TiltRepeat) { $arguments += @('--tilt-repeat', $TiltRepeat) }
if ($TiltRepeatSHA256) { $arguments += @('--tilt-repeat-sha256', $TiltRepeatSHA256) }
if ($BaselineCapture) { $arguments += @('--baseline-capture', $BaselineCapture) }
& $python (Join-Path $repo 'scripts\heavy_resource.py') @arguments
exit $LASTEXITCODE
