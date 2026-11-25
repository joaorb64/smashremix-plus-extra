[CmdletBinding()]
param([switch]$SkipExport, [int]$TimeoutMinutes = 20)

Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'
$repo = (Resolve-Path (Join-Path $PSScriptRoot '..')).Path
$python = Join-Path $repo '.venv\Scripts\python.exe'
if ($env:BLITZ_HEAVY_LOCK_HELD -ne '1') {
    $forwarded = @('-TimeoutMinutes', [string]$TimeoutMinutes)
    if ($SkipExport) { $forwarded += '-SkipExport' }
    $shellExecutable = (Get-Process -Id $PID).Path
    & $python -u (Join-Path $repo 'scripts/heavy_resource.py') --task 'Sub-Zero baseline export and build' --timeout ($TimeoutMinutes * 60) -- $shellExecutable -NoProfile -ExecutionPolicy Bypass -File $PSCommandPath @forwarded
    exit $LASTEXITCODE
}
$activeInput = Join-Path $repo 'src/InputDelay.asm'
$canonicalInput = Join-Path $repo 'smashremix/src/InputDelay.asm'
if ((Get-FileHash -LiteralPath $activeInput).Hash -ne (Get-FileHash -LiteralPath $canonicalInput).Hash) {
    throw 'Restore canonical InputDelay before building.'
}
$started = [DateTime]::UtcNow
$capture = Join-Path $repo ('artifacts/subzero/builds/' + $started.ToString('yyyyMMdd-HHmmss-fff'))
New-Item -ItemType Directory -Path $capture -Force | Out-Null
Push-Location $repo
try {
    if (-not $SkipExport) {
        & $python -u (Join-Path $repo 'scripts/subzero_pipeline.py') --create-if-missing *> (Join-Path $capture 'export.log')
        if ($LASTEXITCODE -ne 0) { throw "Sub-Zero export failed. See $capture" }
    }
    foreach ($required in @('main.bin','character.bin','main_reqlist.txt','character_reqlist.txt','animations/IDLE.bin','animations/ICE_SHOT_GROUND.bin','animations/ICE_SHOT_AIR.bin','ice_shot.bin','moves_data.asm')) {
        if (-not (Test-Path -LiteralPath (Join-Path $repo "extra_characters/SubZero/$required"))) { throw "Missing matched input: $required" }
    }
    & $python -u (Join-Path $repo 'character_appender.py') --single_character SubZero *> (Join-Path $capture 'append.log')
    if ($LASTEXITCODE -ne 0) { throw "Sub-Zero appender failed. See $capture" }
    & $env:ComSpec /d /c 'call patch_extra.bat' *> (Join-Path $capture 'assemble.log')
    if ($LASTEXITCODE -ne 0) { throw "Sub-Zero assembly failed. See $capture" }
    foreach ($output in @('ssb64asm_extra.z64','output.log','logfile.log')) {
        $outputPath = Join-Path $repo $output
        if ((Get-Item -LiteralPath $outputPath).LastWriteTimeUtc -lt $started) { throw "Stale build output: $output" }
        Copy-Item -LiteralPath $outputPath -Destination (Join-Path $capture $output)
    }
    $idMatch = Select-String -LiteralPath (Join-Path $capture 'output.log') -Pattern '^SUBZERO ID: (0x[0-9A-Fa-f]+)' | Select-Object -Last 1
    $added = Select-String -LiteralPath (Join-Path $capture 'output.log') -Pattern 'Added Character:\s*SUBZERO\b'
    if (-not $idMatch -or -not $added) { throw 'Fresh build does not identify Sub-Zero.' }
    $result = [ordered]@{
        character = 'Sub-Zero'; fighter_id = $idMatch.Matches[0].Groups[1].Value
        captured_rom = (Join-Path $capture 'ssb64asm_extra.z64')
        rom_sha256 = (Get-FileHash -LiteralPath (Join-Path $capture 'ssb64asm_extra.z64')).Hash
        symbols = (Join-Path $capture 'logfile.log'); status = 'baseline_build_passed_runtime_unverified'
        signature_ice_shot = 'implemented_offline_runtime_unverified'
    }
    $json = $result | ConvertTo-Json
    Set-Content -LiteralPath (Join-Path $capture 'build.json') -Value $json -Encoding utf8
    Write-Output $json
} finally { Pop-Location }
