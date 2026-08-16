[CmdletBinding()]
param(
    [Parameter(Mandatory = $true)]
    [ValidatePattern('^[A-Za-z0-9_-]+$')]
    [string]$Character,
    [ValidateRange(1, 240)]
    [int]$TimeoutMinutes = 60,
    [switch]$AllowModifiedInputDelay
)

$ErrorActionPreference = 'Stop'
$repo = (Resolve-Path (Join-Path $PSScriptRoot '..\..\..\..')).Path
$package = Join-Path $repo "extra_characters\$Character"
$batch = Join-Path $repo 'build_single_character.bat'
$rom = Join-Path $repo 'smashremix\roms\original.z64'
$activeInput = Join-Path $repo 'src\InputDelay.asm'
$canonicalInput = Join-Path $repo 'smashremix\src\InputDelay.asm'

if (-not (Test-Path -LiteralPath $package -PathType Container)) {
    throw "Character package not found: $package"
}
if (-not (Test-Path -LiteralPath $batch -PathType Leaf)) {
    throw "Build entry point not found: $batch"
}
if (-not (Test-Path -LiteralPath $rom -PathType Leaf)) {
    throw "Required locally owned Remix ROM not found: $rom"
}
if (-not $AllowModifiedInputDelay -and
    (Test-Path -LiteralPath $activeInput) -and
    (Test-Path -LiteralPath $canonicalInput) -and
    ((Get-FileHash $activeInput).Hash -ne (Get-FileHash $canonicalInput).Hash)) {
    throw 'src/InputDelay.asm differs from the canonical source. Restore it or pass -AllowModifiedInputDelay for an intentional test harness.'
}

$diagnostics = Join-Path $repo 'artifacts\agent-workflow'
New-Item -ItemType Directory -Force -Path $diagnostics | Out-Null
$stdout = Join-Path $diagnostics "build-$Character.stdout.log"
$stderr = Join-Path $diagnostics "build-$Character.stderr.log"
$started = Get-Date
$command = "echo $Character|call build_single_character.bat"
$process = Start-Process -FilePath $env:ComSpec -ArgumentList '/d','/s','/c',$command `
    -WorkingDirectory $repo -RedirectStandardOutput $stdout `
    -RedirectStandardError $stderr -PassThru
# Force PowerShell to retain the native process handle. Without this, Windows
# PowerShell can return a blank ExitCode after redirected asynchronous output.
$null = $process.Handle

if (-not $process.WaitForExit($TimeoutMinutes * 60 * 1000)) {
    & taskkill.exe /PID $process.Id /T /F | Out-Null
    throw "Build exceeded $TimeoutMinutes minutes. The launched process tree was terminated."
}
$process.WaitForExit()
$process.Refresh()
if ($process.ExitCode -ne 0) {
    $tail = Get-Content -LiteralPath $stdout -Tail 30 -ErrorAction SilentlyContinue
    throw "Build failed with exit code $($process.ExitCode).`n$($tail -join "`n")"
}

$outputLog = Join-Path $repo 'output.log'
$outputRom = Join-Path $repo 'ssb64asm_extra.z64'
if (-not (Test-Path -LiteralPath $outputLog) -or
    -not (Test-Path -LiteralPath $outputRom)) {
    throw 'Build exited successfully but did not produce output.log and the output ROM.'
}
if ((Get-Item -LiteralPath $outputRom).LastWriteTime -lt $started) {
    throw 'The output ROM is older than this build; refusing stale evidence.'
}

$escaped = [regex]::Escape($Character.ToUpperInvariant())
$match = Select-String -LiteralPath $outputLog -Pattern "^$escaped ID: (0x[0-9A-Fa-f]+)" | Select-Object -Last 1
if (-not $match) {
    throw "Build succeeded but no current fighter ID was found for $Character in output.log."
}

[pscustomobject]@{
    Character = $Character
    FighterId = $match.Matches[0].Groups[1].Value
    Rom = $outputRom
    RomSha256 = (Get-FileHash -LiteralPath $outputRom -Algorithm SHA256).Hash
    Elapsed = (Get-Date) - $started
    BuildLog = $stdout
}
