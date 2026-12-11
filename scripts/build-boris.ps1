[CmdletBinding()]
param(
    [ValidatePattern('^[A-Za-z0-9_-]+$')]
    [string]$Character = 'Boris',
    [ValidateRange(1, 240)]
    [int]$TimeoutMinutes = 30,
    [switch]$AllowModifiedInputDelay,
    [switch]$SkipExport,
    [string]$BlenderPath,
    [string]$BlendPath,
    [string]$Action
)

# Install the existing lock once before building:
# $env:PIPENV_VENV_IN_PROJECT = '1'; python -m pipenv sync
# This entry point never installs, upgrades, or relocks dependencies.
Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'
$repo = (Resolve-Path (Join-Path $PSScriptRoot '..')).Path
$python = Join-Path $repo '.venv\Scripts\python.exe'
$package = Join-Path $repo "extra_characters\$Character"
$sourceRom = Join-Path $repo 'smashremix\roms\original.z64'
$outputRom = Join-Path $repo 'ssb64asm_extra.z64'
$outputLog = Join-Path $repo 'output.log'
$outputSymbols = Join-Path $repo 'logfile.log'
$activeInput = Join-Path $repo 'src\InputDelay.asm'
$canonicalInput = Join-Path $repo 'smashremix\src\InputDelay.asm'
if (-not $SkipExport -and $Character -ne 'Boris') {
    throw 'Blender export targets the Boris package. Use -SkipExport for another diagnostic package.'
}
if ($SkipExport -and ($PSBoundParameters.ContainsKey('BlenderPath') -or
    $PSBoundParameters.ContainsKey('BlendPath') -or $PSBoundParameters.ContainsKey('Action'))) {
    throw '-SkipExport cannot be combined with -BlenderPath, -BlendPath, or -Action.'
}
if ($PSBoundParameters.ContainsKey('Action') -and [string]::IsNullOrWhiteSpace($Action)) {
    throw '-Action must name a Blender Action; omit the option to use animation_sources.json.'
}

foreach ($required in @(
    $python, $sourceRom, $canonicalInput,
    (Join-Path $package 'config.yaml'),
    (Join-Path $package 'main.asm'),
    (Join-Path $repo 'smashremix\assembler\bass.exe'),
    (Join-Path $repo 'smashremix\assembler\rn64crc.exe')
)) {
    if (-not (Test-Path -LiteralPath $required -PathType Leaf)) {
        throw "Missing build prerequisite: $required"
    }
}
if ($SkipExport) {
    foreach ($binary in @('main.bin', 'character.bin')) {
        if (-not (Test-Path -LiteralPath (Join-Path $package $binary) -PathType Leaf)) {
            throw "-SkipExport requires an existing package $binary"
        }
    }
}
if (-not $AllowModifiedInputDelay -and (Test-Path -LiteralPath $activeInput) -and
    ((Get-FileHash -LiteralPath $activeInput).Hash -ne
     (Get-FileHash -LiteralPath $canonicalInput).Hash)) {
    throw 'Generated InputDelay.asm contains a test harness. Restore the canonical file before a clean build, or explicitly use -AllowModifiedInputDelay for a diagnostic build.'
}

$diagnostics = Join-Path $repo 'artifacts\boris\builds'
New-Item -ItemType Directory -Force -Path $diagnostics | Out-Null
# A file lock prevents two invocations from writing the same generated tree.
$lockPath = Join-Path $diagnostics 'build.lock'
try {
    $buildLock = [System.IO.File]::Open($lockPath, 'OpenOrCreate', 'ReadWrite', 'None')
} catch {
    throw "Another scoped build is using this checkout: $lockPath"
}

$started = [DateTime]::UtcNow
$deadline = $started.AddMinutes($TimeoutMinutes)
$runDirectory = Join-Path $diagnostics ($started.ToString('yyyyMMdd-HHmmss-fff') + '-' + $Character)
try {
    New-Item -ItemType Directory -Path $runDirectory | Out-Null
} catch {
    $buildLock.Dispose()
    throw
}
$script:activeBuildProcess = $null

function Invoke-BuildStep {
    param([string]$Name, [string]$Executable, [string[]]$Arguments)
    if ([DateTime]::UtcNow -ge $deadline) {
        throw "Build exceeded $TimeoutMinutes minutes before $Name. Logs: $runDirectory"
    }
    $stdoutPath = Join-Path $runDirectory "$Name.stdout.log"
    $stderrPath = Join-Path $runDirectory "$Name.stderr.log"
    $script:activeBuildProcess = Start-Process -FilePath $Executable -ArgumentList $Arguments `
        -WorkingDirectory $repo -WindowStyle Hidden -RedirectStandardOutput $stdoutPath `
        -RedirectStandardError $stderrPath -PassThru
    # Retain the handle: Windows PowerShell can otherwise return a null exit code.
    $null = $script:activeBuildProcess.Handle
    while (-not $script:activeBuildProcess.WaitForExit(1000)) {
        if ([DateTime]::UtcNow -ge $deadline) {
            throw "Build exceeded $TimeoutMinutes minutes during $Name. Logs: $runDirectory"
        }
    }
    $script:activeBuildProcess.WaitForExit()
    $script:activeBuildProcess.Refresh()
    $stepExitCode = $script:activeBuildProcess.ExitCode
    $script:activeBuildProcess.Dispose()
    $script:activeBuildProcess = $null
    if ($stepExitCode -ne 0) {
        $tail = @(Get-Content -LiteralPath $stdoutPath -Tail 20)
        $tail += @(Get-Content -LiteralPath $stderrPath -Tail 20)
        throw "$Name failed with exit code $stepExitCode. Logs: $runDirectory`n$($tail -join "`n")"
    }
}

function ConvertTo-WindowsArgument {
    param([string]$Value)
    # Start-Process joins ArgumentList; quote Windows argv without a shell.
    $escaped = [regex]::Replace($Value, '(\\*)"', '$1$1\"')
    $escaped = [regex]::Replace($escaped, '(\\+)$', '$1$1')
    return '"' + $escaped + '"'
}

# BEGIN OWNED130 INITIAL STATE (draft; existing legacy defaults remain below)
$script:owned130 = $false
$script:owned130ExporterReport = $null
$script:owned130ProcessedAudio = $null
$script:owned130ProcessedAIFCSHA = $null
# END OWNED130 INITIAL STATE

function Get-PackageHashes {
    $hashes = [ordered]@{}
    # BEGIN OWNED130 FULL SNAPSHOT
    if ($script:owned130) {
        $allOwned = @(Get-ChildItem -LiteralPath $package -Recurse -File |
            ForEach-Object { $_.FullName.Substring($package.Length + 1).Replace('\', '/') })
        foreach ($packageFile in ($allOwned | Sort-Object -Unique)) {
            $hashes[$packageFile] = (Get-FileHash -LiteralPath (Join-Path $package $packageFile) -Algorithm SHA256).Hash
        }
        if ($hashes.Count -ne 130) { throw 'Owned Boris requires its entire exact130 source inventory.' }
        return $hashes
    }
    # END OWNED130 FULL SNAPSHOT
    $packageFiles = @('main.bin', 'character.bin', 'main_reqlist.txt', 'character_reqlist.txt',
                     'profile.json', 'animation_sources.json', 'weapons.json', 'melee.json', 'up_special.json', 'boris.blend')
    # Assembly includes and appender additions participate in the built ROM,
    # even when a Blender export leaves all generated binary assets unchanged.
    $packageFiles += @(Get-ChildItem -LiteralPath $package -Recurse -File |
        # The normal export installs the WAV-derived AIFC before this snapshot.
        # Appending must use that exact sound, even if timestamps would allow
        # the appender's standalone converter to skip an old encoded asset.
        Where-Object { @('.asm', '.yaml', '.bin', '.wav', '.aifc', '.png') -contains $_.Extension -or
            $_.Name -like '*_reqlist.txt' } |
        ForEach-Object { $_.FullName.Substring($package.Length + 1).Replace('\', '/') })
    foreach ($packageFile in ($packageFiles | Sort-Object -Unique)) {
        $packagePath = Join-Path $package $packageFile
        if (Test-Path -LiteralPath $packagePath -PathType Leaf) {
            $hashes[$packageFile] = (Get-FileHash -LiteralPath $packagePath -Algorithm SHA256).Hash
        }
    }
    return $hashes
}

try {
    # BEGIN OWNED130 PREFLIGHT (unconditional for Boris, including -SkipExport)
    if ($Character -eq 'Boris') {
        $ownedPreflightArguments = @('-u', (Join-Path $repo 'scripts/boris/export_owned130.py'),
            '--mode', 'preflight', '--package', $package)
        $ownedPreflightArguments = @($ownedPreflightArguments | ForEach-Object { ConvertTo-WindowsArgument $_ })
        Invoke-BuildStep -Name 'owned-preflight' -Executable $python -Arguments $ownedPreflightArguments
        $ownedPreflight = Get-Content -LiteralPath (Join-Path $runDirectory 'owned-preflight.stdout.log') -Raw | ConvertFrom-Json
        $script:owned130 = [bool]$ownedPreflight.handled
    }
    # END OWNED130 PREFLIGHT
    $sourceRomHash = (Get-FileHash -LiteralPath $sourceRom -Algorithm SHA256).Hash
    $audioEncoderPath = Join-Path $repo 'smashremix_extra/audio/vadpcm.py'
    $audioEncoderHash = (Get-FileHash -LiteralPath $audioEncoderPath -Algorithm SHA256).Hash
    $exportManifest = $null
    if (-not $SkipExport) {
        $exportArguments = @('-u', (Join-Path $repo 'scripts\humanoid_pipeline.py'),
                            '--rom', $sourceRom, '--build-lock-held')
        if ($Action) { $exportArguments += @('--action', $Action) }
        if ($BlendPath) { $exportArguments += @('--blend', $BlendPath) }
        if ($BlenderPath) { $exportArguments += @('--blender', $BlenderPath) }
        # BEGIN OWNED130 DONOR + DIRECT OUTPUT
        if ($script:owned130) {
            $ownedDonor = Join-Path $runDirectory 'owned-donor'
            $ownedOutput = Join-Path $runDirectory 'owned-export'
            $ownedDonorArguments = @('-u', (Join-Path $repo 'scripts/boris/export_owned130.py'), '--mode', 'donor',
                '--package', $package, '--original-rom', $sourceRom, '--output', $ownedDonor)
            $ownedDonorArguments = @($ownedDonorArguments | ForEach-Object { ConvertTo-WindowsArgument $_ })
            Invoke-BuildStep -Name 'owned-donor' -Executable $python -Arguments $ownedDonorArguments
            $exportArguments += @('--owned-donor', $ownedDonor, '--owned-output', $ownedOutput)
        }
        # END OWNED130 DONOR + DIRECT OUTPUT
        $exportArguments = @($exportArguments | ForEach-Object { ConvertTo-WindowsArgument $_ })
        Invoke-BuildStep -Name 'export' -Executable $python -Arguments $exportArguments
        $exportResult = Get-Content -LiteralPath (Join-Path $runDirectory 'export.stdout.log') -Raw | ConvertFrom-Json
        $exportManifest = $exportResult.export_manifest
        if (-not (Test-Path -LiteralPath $exportManifest -PathType Leaf)) {
            throw 'Export did not identify its completed manifest.'
        }
        # BEGIN OWNED130 CURRENT REPORT
        if ($script:owned130) {
            if ($exportResult.schema -ne 'boris-owned130-current-export-v1' -or -not $exportResult.passed -or
                -not $exportResult.managed97_exact -or -not $exportResult.source130_unchanged) {
                throw 'Owned export did not return its actual passed current97/98 report.'
            }
            $script:owned130ExporterReport = $exportResult.exporter_report
            $expectedCurrentReport = Join-Path (Join-Path (Join-Path $runDirectory 'owned-export') 'generated98-active') 'report.json'
            if ([IO.Path]::GetFullPath($script:owned130ExporterReport) -ne [IO.Path]::GetFullPath($expectedCurrentReport)) {
                throw 'Owned exporter report is not this current active export.'
            }
            if (-not (Test-Path -LiteralPath $script:owned130ExporterReport -PathType Leaf)) {
                throw 'Current owned exporter report is missing; no retained report fallback.'
            }
            if ((Get-FileHash -LiteralPath $script:owned130ExporterReport -Algorithm SHA256).Hash.ToLowerInvariant() -ne
                $exportResult.exporter_report_RAW) { throw 'Current owned exporter report bytes differ.' }
            $expectedCurrentManifest = Join-Path (Join-Path $runDirectory 'owned-export') 'export.json'
            if ([IO.Path]::GetFullPath($exportManifest) -ne [IO.Path]::GetFullPath($expectedCurrentManifest)) {
                throw 'Owned exporter returned a foreign or stale manifest.'
            }
        }
        # END OWNED130 CURRENT REPORT
    }
    $packageHashes = Get-PackageHashes
    Invoke-BuildStep -Name 'append' -Executable $python -Arguments @(
        '-u', ('"{0}"' -f (Join-Path $repo 'character_appender.py')),
        '--single_character', $Character
    )
    # BEGIN OWNED130 DERIVED AUDIO BEFORE ASSEMBLY
    if ($script:owned130) {
        $processedOwnedPackage = Join-Path $repo 'build/extra_characters/Boris'
        $ownedAudioArguments = @('-u', (Join-Path $repo 'scripts/boris/export_owned130.py'), '--mode', 'processed-audio',
            '--package', $package, '--processed', $processedOwnedPackage)
        if (-not $SkipExport) { $ownedAudioArguments += @('--manifest', $exportManifest) }
        $ownedAudioArguments = @($ownedAudioArguments | ForEach-Object { ConvertTo-WindowsArgument $_ })
        Invoke-BuildStep -Name 'owned-processed-audio' -Executable $python -Arguments $ownedAudioArguments
        $script:owned130ProcessedAudio = Join-Path $runDirectory 'owned-processed-audio.stdout.log'
        $ownedAudioResult = Get-Content -LiteralPath $script:owned130ProcessedAudio -Raw | ConvertFrom-Json
        if (-not $ownedAudioResult.processed_AIFC_exact -or -not $ownedAudioResult.source130_unchanged) {
            throw 'Owned processed audio did not retain actual derived-AIFC/source identity.'
        }
        $script:owned130ProcessedAIFCSHA = (Get-FileHash -LiteralPath (Join-Path $processedOwnedPackage 'sounds/i_am_invincible.aifc') -Algorithm SHA256).Hash
    }
    # END OWNED130 DERIVED AUDIO BEFORE ASSEMBLY
    Invoke-BuildStep -Name 'assemble' -Executable $env:ComSpec -Arguments @(
        '/d', '/s', '/c', ('call "{0}"' -f (Join-Path $repo 'patch_extra.bat'))
    )
    foreach ($freshOutput in @($outputRom, $outputLog, $outputSymbols)) {
        if (-not (Test-Path -LiteralPath $freshOutput -PathType Leaf) -or
            (Get-Item -LiteralPath $freshOutput).LastWriteTimeUtc -lt $started) {
            throw "Build did not produce a fresh output: $freshOutput"
        }
    }
    if ((Get-Item -LiteralPath $outputRom).Length -lt 0x1000) {
        throw 'Output ROM is too small to contain an N64 program.'
    }
    $characterPattern = [regex]::Escape($Character.ToUpperInvariant())
    $idMatch = Select-String -LiteralPath $outputLog `
        -Pattern "^$characterPattern ID: (0x[0-9A-Fa-f]+)" | Select-Object -Last 1
    $addedMatch = Select-String -LiteralPath $outputLog `
        -Pattern "Added Character:\s*$characterPattern\b" | Select-Object -Last 1
    if (-not $idMatch -or -not $addedMatch) {
        throw "Fresh assembler log did not identify the added $Character fighter. See $outputLog"
    }
    $romHash = (Get-FileHash -LiteralPath $outputRom -Algorithm SHA256).Hash
    $capturedRom = Join-Path $runDirectory "$Character.z64"
    $capturedSymbols = Join-Path $runDirectory 'symbols.log'
    Copy-Item -LiteralPath $outputRom -Destination $capturedRom
    Copy-Item -LiteralPath $outputSymbols -Destination $capturedSymbols
    Copy-Item -LiteralPath $outputLog -Destination (Join-Path $runDirectory 'output.log')
    if ((Get-FileHash -LiteralPath $capturedRom -Algorithm SHA256).Hash -ne $romHash) {
        throw 'Captured ROM differs from the verified build output.'
    }
    $currentHashes = Get-PackageHashes
    if ((Get-FileHash -LiteralPath $audioEncoderPath -Algorithm SHA256).Hash -ne $audioEncoderHash) {
        throw 'The audio encoder changed during the build; sound provenance cannot be verified.'
    }
    if ($currentHashes.Count -ne $packageHashes.Count) {
        throw 'Package inputs were added or removed during the build; provenance cannot be verified.'
    }
    foreach ($packageFile in $packageHashes.Keys) {
        if (-not $currentHashes.Contains($packageFile) -or $currentHashes[$packageFile] -ne $packageHashes[$packageFile]) {
            throw "Package input changed during the build: $packageFile"
        }
    }
    $result = [ordered]@{
        character = $Character
        fighter_id = $idMatch.Matches[0].Groups[1].Value
        started_utc = $started.ToString('o')
        finished_utc = [DateTime]::UtcNow.ToString('o')
        duration_seconds = [math]::Round(([DateTime]::UtcNow - $started).TotalSeconds, 2)
        rom = $outputRom
        captured_rom = $capturedRom
        rom_sha256 = $romHash
        symbols = $capturedSymbols
        symbols_sha256 = (Get-FileHash -LiteralPath $capturedSymbols -Algorithm SHA256).Hash
        source_rom_sha256 = $sourceRomHash
        audio_encoder_sha256 = $audioEncoderHash
        package_sha256 = $packageHashes
        logs = $runDirectory
        export_skipped = [bool]$SkipExport
        export_manifest = $exportManifest
        diagnostic_input_allowed = [bool]$AllowModifiedInputDelay
        status = 'build_passed_runtime_not_tested'
    }
    # BEGIN OWNED130 POST-ASSEMBLY AIFC GUARD
    if ($script:owned130) {
        if ((Get-FileHash -LiteralPath (Join-Path $processedOwnedPackage 'sounds/i_am_invincible.aifc') -Algorithm SHA256).Hash -ne
            $script:owned130ProcessedAIFCSHA) { throw 'Actual processed AIFC changed after its pre-assembly identity check.' }
    }
    # END OWNED130 POST-ASSEMBLY AIFC GUARD
    # BEGIN OWNED130 BUILD METADATA
    if ($script:owned130) {
        $result['actual_source_role'] = 'owned130'
        $result['source_required_files'] = 130
        $result['whole130_source_snapshot'] = $true
        $result['exporter_report'] = $script:owned130ExporterReport
        $result['owned_export_skipped'] = [bool]$SkipExport
        $result['derived_AIFC_check'] = $script:owned130ProcessedAudio
        $result['derived_AIFC_SHA256'] = $script:owned130ProcessedAIFCSHA
        $result['owned_preflight'] = Join-Path $runDirectory 'owned-preflight.stdout.log'
    }
    # END OWNED130 BUILD METADATA
    $json = $result | ConvertTo-Json -Depth 5
    $json | Set-Content -LiteralPath (Join-Path $runDirectory 'build.json') -Encoding UTF8
    $json | Set-Content -LiteralPath (Join-Path $diagnostics 'latest-build.json') -Encoding UTF8
    Write-Output $json
} finally {
    try {
        if ($null -ne $script:activeBuildProcess) {
            try {
                if (-not $script:activeBuildProcess.HasExited) {
                    & taskkill.exe /PID $script:activeBuildProcess.Id /T /F | Out-Null
                    $script:activeBuildProcess.WaitForExit(5000) | Out-Null
                }
            } finally {
                $script:activeBuildProcess.Dispose()
                $script:activeBuildProcess = $null
            }
        }
        # Preserve an assembler failure before a later build overwrites output.log.
        if ((Test-Path -LiteralPath $outputLog -PathType Leaf) -and
            (Get-Item -LiteralPath $outputLog).LastWriteTimeUtc -ge $started) {
            Copy-Item -LiteralPath $outputLog -Destination (Join-Path $runDirectory 'output.log') -ErrorAction Continue
        }
    } finally {
        $buildLock.Dispose()
    }
}
