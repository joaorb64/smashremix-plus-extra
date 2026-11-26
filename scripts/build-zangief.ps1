[CmdletBinding()]
param([switch]$SkipExport, [int]$TimeoutMinutes = 20)

Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'
$repo = (Resolve-Path (Join-Path $PSScriptRoot '..')).Path
$python = Join-Path $repo '.venv\Scripts\python.exe'
$buildArguments = @((Join-Path $repo 'scripts/zangief/build.py'))
if ($SkipExport) { $buildArguments += '--skip-export' }
if ($env:BLITZ_HEAVY_LOCK_HELD -eq '1') {
    & $python @buildArguments
    exit $LASTEXITCODE
}
& $python (Join-Path $repo 'scripts/heavy_resource.py') --task 'Zangief SPD lariat export and scoped build' --timeout ($TimeoutMinutes * 60) -- $python @buildArguments
exit $LASTEXITCODE
