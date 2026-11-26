[CmdletBinding()]
param([switch]$SkipExport,[int]$TimeoutMinutes=20)
$ErrorActionPreference='Stop'
$repo=(Resolve-Path (Join-Path $PSScriptRoot '..')).Path
$python=Join-Path $repo '.venv\Scripts\python.exe'
$arguments=@('--task','Sub-Zero export and scoped build','--timeout',($TimeoutMinutes*60),'--',
    $python,(Join-Path $repo 'scripts\subzero\build.py'))
if ($SkipExport) { $arguments+='--skip-export' }
& $python (Join-Path $repo 'scripts\heavy_resource.py') @arguments
exit $LASTEXITCODE
