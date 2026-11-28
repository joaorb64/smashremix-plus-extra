[CmdletBinding()]
param([switch]$SkipExport, [int]$TimeoutMinutes = 20,
      [string]$Normal41Backup27, [string]$Normal41Repeat, [string]$Normal41RepeatSHA256)

Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'
$repo = (Resolve-Path (Join-Path $PSScriptRoot '..')).Path
$python = Join-Path $repo '.venv\Scripts\python.exe'
if ($env:BLITZ_HEAVY_LOCK_HELD -ne '1') {
    $currentPowerShell = (Get-Process -Id $PID).Path
    $forwarded = @('-TimeoutMinutes', [string]$TimeoutMinutes)
    if ($SkipExport) { $forwarded += '-SkipExport' }
    if ($Normal41Backup27) { $forwarded += @('-Normal41Backup27', $Normal41Backup27) }
    if ($Normal41Repeat) { $forwarded += @('-Normal41Repeat', $Normal41Repeat) }
    if ($Normal41RepeatSHA256) { $forwarded += @('-Normal41RepeatSHA256', $Normal41RepeatSHA256) }
    & $python -u (Join-Path $repo 'scripts/heavy_resource.py') --task 'Mises original signature export and build' --timeout ($TimeoutMinutes * 60) -- $currentPowerShell -NoProfile -ExecutionPolicy Bypass -File $PSCommandPath @forwarded
    exit $LASTEXITCODE
}
$activeInput = Join-Path $repo 'src/InputDelay.asm'
$canonicalInput = Join-Path $repo 'smashremix/src/InputDelay.asm'
if ((Get-FileHash -LiteralPath $activeInput).Hash -ne (Get-FileHash -LiteralPath $canonicalInput).Hash) {
    throw 'Restore canonical InputDelay before building.'
}
if (Test-Path -LiteralPath (Join-Path $repo 'extra_characters/Mises/normal-source.json')) {
    if (-not $Normal41Backup27) { throw 'Matched41 requires the actual complete original27 backup.' }
    $normalArgs = @('--backup27', $Normal41Backup27)
    if ($SkipExport) { $normalArgs += '--skip-export' }
    if ($Normal41Repeat) { $normalArgs += @('--repeat', $Normal41Repeat) }
    if ($Normal41RepeatSHA256) { $normalArgs += @('--repeat-sha256', $Normal41RepeatSHA256) }
    Push-Location $repo
    try {
        & $python -u (Join-Path $repo 'scripts/mises/normal41_build.py') @normalArgs
        exit $LASTEXITCODE
    } finally { Pop-Location }
}
if ($Normal41Backup27 -or $Normal41Repeat -or $Normal41RepeatSHA256) {
    throw 'Matched41 options require the installed complete41 source package.'
}
$started = [DateTime]::UtcNow
$capture = Join-Path $repo ('artifacts/mises/builds/' + $started.ToString('yyyyMMdd-HHmmss-fff'))
New-Item -ItemType Directory -Path $capture -Force | Out-Null
Push-Location $repo
try {
    if (-not $SkipExport) {
        & $python -u (Join-Path $repo 'scripts/mises_pipeline.py') --create-if-missing *> (Join-Path $capture 'export.log')
        if ($LASTEXITCODE -ne 0) { throw "Mises export failed. See $capture" }
    }
    foreach ($required in @('main.bin','character.bin','main_reqlist.txt','character_reqlist.txt','animations/IDLE.bin')) {
        if (-not (Test-Path -LiteralPath (Join-Path $repo "extra_characters/Mises/$required"))) { throw "Missing matched input: $required" }
    }
    & $python -u (Join-Path $repo 'scripts/mises/verify_package.py') *> (Join-Path $capture 'verify-inputs.log')
    if ($LASTEXITCODE -ne 0) { throw 'Mises source/runtime/export set is not matched.' }
    $package = Join-Path $repo 'extra_characters/Mises'
    $manifest = Get-Content -LiteralPath (Join-Path $package 'export-manifest.json') -Raw | ConvertFrom-Json
    $contract = Get-Content -LiteralPath (Join-Path $package 'signature-contract.json') -Raw | ConvertFrom-Json
    $names = @($manifest.files.PSObject.Properties.Name) + @($manifest.runtime_sources.PSObject.Properties.Name) + @('export-manifest.json','profile.json','main_reqlist.txt','character_reqlist.txt','source-provenance.json','portrait.png','stock_icon_0.png')
    $snapshot = [ordered]@{}
    foreach ($name in ($names | Sort-Object -Unique)) {
        $sourcePath = Join-Path $package $name
        $snapshot[$name] = (Get-FileHash -LiteralPath $sourcePath).Hash.ToLowerInvariant()
        $destination = Join-Path (Join-Path $capture 'inputs') $name
        New-Item -ItemType Directory -Path (Split-Path -Parent $destination) -Force | Out-Null
        Copy-Item -LiteralPath $sourcePath -Destination $destination
    }
    $snapshot | ConvertTo-Json -Depth 10 | Set-Content -LiteralPath (Join-Path $capture 'source-inputs.json') -Encoding utf8
    & $python -u (Join-Path $repo 'character_appender.py') --single_character Mises *> (Join-Path $capture 'append.log')
    if ($LASTEXITCODE -ne 0) { throw "Mises appender failed. See $capture" }
    & $env:ComSpec /d /c 'call patch_extra.bat' *> (Join-Path $capture 'assemble.log')
    if ($LASTEXITCODE -ne 0) { throw "Mises assembly failed. See $capture" }
    foreach ($output in @('ssb64asm_extra.z64','output.log','logfile.log')) {
        $outputPath = Join-Path $repo $output
        if ((Get-Item -LiteralPath $outputPath).LastWriteTimeUtc -lt $started) { throw "Stale build output: $output" }
        Copy-Item -LiteralPath $outputPath -Destination (Join-Path $capture $output)
    }
    Copy-Item -LiteralPath (Join-Path $repo 'src/File.asm') -Destination (Join-Path $capture 'File.asm')
    Copy-Item -LiteralPath (Join-Path $repo 'build/extra_characters/Mises') -Destination (Join-Path $capture 'package') -Recurse
    foreach ($name in $snapshot.Keys) {
        if ((Get-FileHash -LiteralPath (Join-Path $package $name)).Hash.ToLowerInvariant() -ne $snapshot[$name]) { throw "Mises input changed during build: $name" }
    }
    $idMatch = Select-String -LiteralPath (Join-Path $capture 'output.log') -Pattern '^MISES ID: (0x[0-9A-Fa-f]+)' | Select-Object -Last 1
    $added = Select-String -LiteralPath (Join-Path $capture 'output.log') -Pattern 'Added Character:\s*MISES\b'
    if (-not $idMatch -or -not $added) { throw 'Fresh build does not identify Mises.' }
    $result = [ordered]@{
        character = 'Mises'; fighter_id = $idMatch.Matches[0].Groups[1].Value
        captured_rom = (Join-Path $capture 'ssb64asm_extra.z64')
        rom_sha256 = (Get-FileHash -LiteralPath (Join-Path $capture 'ssb64asm_extra.z64')).Hash
        symbols = (Join-Path $capture 'logfile.log')
        symbols_sha256 = (Get-FileHash -LiteralPath (Join-Path $capture 'logfile.log')).Hash.ToLowerInvariant()
        file_definitions_sha256 = (Get-FileHash -LiteralPath (Join-Path $capture 'File.asm')).Hash.ToLowerInvariant()
        source_inputs_sha256 = (Get-FileHash -LiteralPath (Join-Path $capture 'source-inputs.json')).Hash.ToLowerInvariant()
        status = 'signature_build_passed_runtime_unverified'
        custom_moves = @($contract.implemented)
    }
    $json = $result | ConvertTo-Json
    Set-Content -LiteralPath (Join-Path $capture 'build.json') -Value $json -Encoding utf8
    Write-Output $json
} finally { Pop-Location }
