[CmdletBinding()]
param([switch]$SkipExport)
$ErrorActionPreference = 'Stop'
$repo = (Resolve-Path (Join-Path $PSScriptRoot '..')).Path
$python = Join-Path $repo '.venv\Scripts\python.exe'
$arguments = @('--task', 'Scorpion export and scoped build', '--timeout', '3600', '--',
               $python, (Join-Path $repo 'scripts\scorpion\build.py'))
if ($SkipExport) { $arguments += '--skip-export' }
& $python (Join-Path $repo 'scripts\heavy_resource.py') @arguments
exit $LASTEXITCODE
