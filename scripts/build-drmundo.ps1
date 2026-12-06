[CmdletBinding()]
param([switch]$SkipExport)
$ErrorActionPreference = 'Stop'
$repo = (Resolve-Path (Join-Path $PSScriptRoot '..')).Path
$python = Join-Path $repo '.venv\Scripts\python.exe'
$manifest = Get-Content -LiteralPath (Join-Path $repo 'extra_characters\DrMundo\source-manifest.json') -Raw | ConvertFrom-Json
$operationalSeconds = if ($manifest.own_original_arrival) { 12600 } else { 5400 }
# Root launches this wrapper after the shared lease is free. Queue waiting is
# not covered by the approved12600 operational envelope.
$arguments = @('--task', 'DrMundo export and scoped build', '--timeout', [string]$operationalSeconds, '--',
               $python, (Join-Path $repo 'scripts\drmundo\build.py'))
if ($SkipExport) { $arguments += '--skip-export' }
& $python (Join-Path $repo 'scripts\heavy_resource.py') @arguments
exit $LASTEXITCODE
