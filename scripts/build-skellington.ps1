[CmdletBinding()]
param(
    [ValidatePattern('^[A-Za-z0-9_-]+$')]
    [string]$Character = 'Skellington',
    [ValidateRange(1, 240)]
    [int]$TimeoutMinutes = 30,
    [switch]$AllowModifiedInputDelay,
    [switch]$SkipExport,
    [string]$MatchedExportManifest,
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
$vanillaRom = Join-Path $repo 'smashremix\roms\ssb.rom'
$sourceRom = Join-Path $repo 'smashremix\roms\original.z64'
$outputRom = Join-Path $repo 'ssb64asm_extra.z64'
$outputLog = Join-Path $repo 'output.log'
$outputSymbols = Join-Path $repo 'logfile.log'
$activeInput = Join-Path $repo 'src\InputDelay.asm'
$canonicalInput = Join-Path $repo 'smashremix\src\InputDelay.asm'
if (-not $SkipExport -and $Character -ne 'Skellington') {
    throw 'Blender export targets the Skellington package. Use -SkipExport for another diagnostic package.'
}
if ($SkipExport -and ($PSBoundParameters.ContainsKey('BlenderPath') -or
    $PSBoundParameters.ContainsKey('BlendPath') -or $PSBoundParameters.ContainsKey('Action'))) {
    throw '-SkipExport cannot be combined with -BlenderPath, -BlendPath, or -Action.'
}
if ($PSBoundParameters.ContainsKey('Action') -and [string]::IsNullOrWhiteSpace($Action)) {
    throw '-Action must name a Blender Action; omit the option to use animation_sources.json.'
}

foreach ($required in @(
    $python, $vanillaRom, $sourceRom, $canonicalInput,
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

$diagnostics = Join-Path $repo 'artifacts\skellington\builds'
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

function Get-PackageHashes {
    param([switch]$IncludeAllOwnedInputs)
    $hashes = [ordered]@{}
    $packageFiles = @('main.bin', 'character.bin', 'main_reqlist.txt', 'character_reqlist.txt',
                     'animations/IDLE.bin', 'animations/TAUNT.bin', 'profile.json', 'animation_sources.json')
    # Assembly includes and appender additions participate in the built ROM,
    # even when a Blender export leaves the binary assets unchanged.
    $packageFiles += @(Get-ChildItem -LiteralPath $package -Recurse -File |
        Where-Object { @('.blend1', '.blend2') -notcontains $_.Extension -and ($IncludeAllOwnedInputs -or $_.Name -ne 'ENTRANCE_STUDY.md') } |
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
    $sourceRomHash = (Get-FileHash -LiteralPath $sourceRom -Algorithm SHA256).Hash
    $vanillaRomHash = (Get-FileHash -LiteralPath $vanillaRom -Algorithm SHA256).Hash
    $exportManifest = $null
    if ($MatchedExportManifest) {
        if (-not $SkipExport) { throw '-MatchedExportManifest describes the installed set and requires -SkipExport.' }
        $exportManifest = (Resolve-Path -LiteralPath $MatchedExportManifest).Path
    }
    if (-not $SkipExport) {
        $exportArguments = @('-u', (Join-Path $repo 'scripts\skellington_pipeline.py'),
                            '--rom', $sourceRom, '--build-lock-held')
        if ($Action) { $exportArguments += @('--action', $Action) }
        if ($BlendPath) { $exportArguments += @('--blend', $BlendPath) }
        if ($BlenderPath) { $exportArguments += @('--blender', $BlenderPath) }
        $exportArguments = @($exportArguments | ForEach-Object { ConvertTo-WindowsArgument $_ })
        Invoke-BuildStep -Name 'export' -Executable $python -Arguments $exportArguments
        $exportResult = Get-Content -LiteralPath (Join-Path $runDirectory 'export.stdout.log') -Raw | ConvertFrom-Json
        $exportManifest = $exportResult.export_manifest
        if (-not (Test-Path -LiteralPath $exportManifest -PathType Leaf)) {
            throw 'Export did not identify its completed manifest.'
        }
    }
    $owned107 = $Character -eq 'Skellington' -and (
        (Test-Path -LiteralPath (Join-Path $package 'movement_feedback.json')) -or
        (Test-Path -LiteralPath (Join-Path $package 'movement_feedback.blend')))
    $ownedExportManifestHash = $null
    if ($owned107) {
        if (-not $exportManifest) { throw 'Owned107 requires its completed current export manifest, including with -SkipExport.' }
        $ownedArguments = @('-B', '-m', 'scripts.skellington.movement_owned107_pipeline_v1',
                            '--package', $package, '--check-export', $exportManifest)
        $ownedArguments = @($ownedArguments | ForEach-Object { ConvertTo-WindowsArgument $_ })
        Invoke-BuildStep -Name 'owned-source' -Executable $python -Arguments $ownedArguments
        $ownedExportManifestHash = (Get-FileHash -LiteralPath $exportManifest -Algorithm SHA256).Hash
    }
    $packageHashes = Get-PackageHashes -IncludeAllOwnedInputs:$owned107
    $capturedInputs = Join-Path $runDirectory 'inputs'
    New-Item -ItemType Directory -Path $capturedInputs | Out-Null
    foreach ($relative in $packageHashes.Keys) {
        $destination = Join-Path $capturedInputs $relative
        New-Item -ItemType Directory -Force -Path (Split-Path -Parent $destination) | Out-Null
        Copy-Item -LiteralPath (Join-Path $package $relative) -Destination $destination
        if ((Get-FileHash -LiteralPath $destination -Algorithm SHA256).Hash -ne $packageHashes[$relative]) { throw "Captured input differs: $relative" }
    }
    Invoke-BuildStep -Name 'append' -Executable $python -Arguments @(
        '-u', ('"{0}"' -f (Join-Path $repo 'character_appender.py')),
        '--single_character', $Character
    )
    Invoke-BuildStep -Name 'assemble' -Executable $env:ComSpec -Arguments @(
        '/d', '/s', '/c', ('call "{0}"' -f (Join-Path $repo 'patch_extra.bat'))
    )
    Copy-Item -LiteralPath (Join-Path $repo "build\extra_characters\$Character") -Destination (Join-Path $runDirectory 'package') -Recurse
    Copy-Item -LiteralPath (Join-Path $repo 'src\File.asm') -Destination (Join-Path $runDirectory 'File.asm')
    Copy-Item -LiteralPath $activeInput -Destination (Join-Path $runDirectory 'InputDelay.asm')
    Copy-Item -LiteralPath $canonicalInput -Destination (Join-Path $runDirectory 'canonical-InputDelay.asm')
    if ($exportManifest) {
        Copy-Item -LiteralPath $exportManifest -Destination (Join-Path $runDirectory 'export.json')
        $exportInfo = Get-Content -LiteralPath $exportManifest -Raw | ConvertFrom-Json
        if ($owned107) {
            if ((Get-FileHash -LiteralPath $exportManifest -Algorithm SHA256).Hash -ne $ownedExportManifestHash -or
                $exportInfo.schema -ne 'skellington-owned107-normal-pipeline-v1') {
                throw 'Owned107 current export manifest changed during the build.'
            }
            if ((Get-FileHash -LiteralPath $exportInfo.exporter_report -Algorithm SHA256).Hash -ne $exportInfo.exporter_report_sha256) {
                throw 'Owned107 current exporter report changed during the build.'
            }
            Copy-Item -LiteralPath $exportInfo.exporter_report -Destination (Join-Path $runDirectory 'export-report.json')
            Copy-Item -LiteralPath $exportInfo.donor_dir -Destination (Join-Path $runDirectory 'donor') -Recurse
        } else {
            $stageDirectory = $exportInfo.stage
            Copy-Item -LiteralPath (Join-Path $stageDirectory 'package\report.json') -Destination (Join-Path $runDirectory 'export-report.json')
            if (Test-Path -LiteralPath (Join-Path $stageDirectory 'donor') -PathType Container) {
                Copy-Item -LiteralPath (Join-Path $stageDirectory 'donor') -Destination (Join-Path $runDirectory 'donor') -Recurse
            }
        }
    }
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
    $currentHashes = Get-PackageHashes -IncludeAllOwnedInputs:$owned107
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
        vanilla_rom_sha256 = $vanillaRomHash
        package_sha256 = $packageHashes
        logs = $runDirectory
        export_skipped = [bool]$SkipExport
        export_manifest = $exportManifest
        diagnostic_input_allowed = [bool]$AllowModifiedInputDelay
        status = 'build_passed_runtime_not_tested'
    }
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
