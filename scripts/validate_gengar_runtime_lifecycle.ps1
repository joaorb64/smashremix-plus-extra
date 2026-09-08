[CmdletBinding(DefaultParameterSetName = 'Capture')]
param(
    [Parameter(ParameterSetName = 'Capture')]
    [string]$RomPath,

    [Parameter(ParameterSetName = 'Capture')]
    [ValidateSet('Css','Spawn','Idle','Movement','JumpFall','Shield','Articulation','Damage','DeathRespawn')]
    [string]$ThroughStage = 'Css',

    [Parameter(ParameterSetName = 'Capture')]
    [string]$EvidenceDirectory,

    [Parameter(ParameterSetName = 'Capture')]
    [string]$AnimationTimelinePath,

    [Parameter(ParameterSetName = 'Capture')]
    [ValidatePattern('^[0-9A-Fa-f]{64}$')]
    [string]$ExpectedRomSha256,

    [Parameter(ParameterSetName = 'Capture')]
    [ValidatePattern('^(0x)?[0-9A-Fa-f]{1,2}$')]
    [string]$FighterId,

    [Parameter(ParameterSetName = 'Capture')]
    [ValidateRange(45, 240)]
    [int]$TimeoutSeconds = 120,

    [Parameter(ParameterSetName = 'Capture')]
    [switch]$StopEmulatorOnExit,

    [Parameter(Mandatory = $true, ParameterSetName = 'Finalize')]
    [string]$FinalizeRunReport,

    [Parameter(Mandatory = $true, ParameterSetName = 'Finalize')]
    [string]$DurableReport,

    [Parameter(Mandatory = $true, ParameterSetName = 'Finalize')]
    [ValidateSet(
        'css_and_spawn_model_intact',
        'right_arm_runtime_mechanical',
        'right_leg_runtime_mechanical',
        'full_model_runtime_diagnostics',
        'runtime_lifecycle'
    )]
    [ValidateCount(1, 5)]
    [string[]]$ApproveGate,

    [Parameter(Mandatory = $true, ParameterSetName = 'Finalize')]
    [ValidateSet('passed')]
    [string]$ManualVerdict,

    [Parameter(Mandatory = $true, ParameterSetName = 'Finalize')]
    [ValidateNotNullOrEmpty()]
    [string]$ReviewedBy,

    [Parameter(Mandatory = $true, ParameterSetName = 'Finalize')]
    [ValidateNotNullOrEmpty()]
    [string]$ReviewNote
)

<#
.SYNOPSIS
Captures the ordered Gengar Model ABI v1 runtime lifecycle in Project64.

.DESCRIPTION
Every invocation starts from a clean emulator launch through the checked CSS
and VS launchers. Use -ThroughStage for progressive gates: inspect the output
from one invocation before advancing to the next. The CSS and spawn launchers
provide automated model/exception checks. Later captures deliberately remain
manual visual gates; process responsiveness cannot prove animation, damage,
death, or respawn correctness.

The Finalize parameter set is offline-only. After a human has reviewed the
captured screenshots, it rechecks every capture hash and the current Model ABI
identity, then emits candidate durable evidence for only the explicitly named
gate or gates. It never starts or controls Project64.

The script never edits source files, InputDelay, the ROM, or Project64 config.
It writes only evidence beneath artifacts/ by default.
#>

$ErrorActionPreference = 'Stop'
$repo = (Resolve-Path (Join-Path $PSScriptRoot '..')).Path
$control = Join-Path $PSScriptRoot 'control_project64.ps1'
$capture = Join-Path $PSScriptRoot 'capture_project64.ps1'
$cssLauncher = Join-Path $PSScriptRoot 'launch_gengar_css.ps1'
$vsLauncher = Join-Path $PSScriptRoot 'launch_gengar_vs.ps1'
$packageAnimation = Join-Path $repo 'extra_characters\Gengar\animations\ARTICULATION_TEST.bin'
$modelContract = Join-Path $repo 'extra_characters\Gengar\model-abi-v1.json'
$modelContractHelper = Join-Path $repo 'scripts\gengar_model_contract.py'
$packageCharacter = Join-Path $repo 'extra_characters\Gengar\character.bin'
$packageBlend = Join-Path $repo 'extra_characters\Gengar\Gengar_Stadium2_Assets\gengar_model_v1.blend'
$inputDelay = Join-Path $repo 'src\InputDelay.asm'
$canonicalInputDelay = Join-Path $repo 'smashremix\src\InputDelay.asm'
$stageOrder = @('Css','Spawn','Idle','Movement','JumpFall','Shield','Articulation','Damage','DeathRespawn')
$runtimeGateMinimumStage = [ordered]@{
    css_and_spawn_model_intact = 'Spawn'
    right_arm_runtime_mechanical = 'Articulation'
    right_leg_runtime_mechanical = 'Articulation'
    full_model_runtime_diagnostics = 'Articulation'
    runtime_lifecycle = 'DeathRespawn'
}

function Get-Sha256 {
    param([Parameter(Mandatory = $true)][string]$Path)
    return (Get-FileHash -LiteralPath $Path -Algorithm SHA256).Hash.ToLowerInvariant()
}

function Get-CurrentModelAbiEvidence {
    foreach ($required in @($modelContract, $modelContractHelper, $packageCharacter, $packageBlend)) {
        if (-not (Test-Path -LiteralPath $required -PathType Leaf)) {
            throw "Required Model ABI file not found: $required"
        }
    }
    $contract = Get-Content -LiteralPath $modelContract -Raw | ConvertFrom-Json
    $definitionOutput = @(& python $modelContractHelper --definition-sha256 2>&1)
    if ($LASTEXITCODE -ne 0) {
        throw "Could not compute Model ABI definition hash: $($definitionOutput -join [Environment]::NewLine)"
    }
    $contractDefinitionHash = ($definitionOutput | Select-Object -Last 1).Trim().ToLowerInvariant()
    if ($contractDefinitionHash -notmatch '^[0-9a-f]{64}$') {
        throw "Invalid Model ABI definition hash: $contractDefinitionHash"
    }
    $characterHash = Get-Sha256 $packageCharacter
    $blendHash = Get-Sha256 $packageBlend
    if ($null -ne $contract.outputs.character.sha256 -and
        $characterHash -ne ([string]$contract.outputs.character.sha256).ToLowerInvariant()) {
        throw 'Package character.bin differs from the Model ABI manifest.'
    }
    if ($null -ne $contract.outputs.blender.sha256 -and
        $blendHash -ne ([string]$contract.outputs.blender.sha256).ToLowerInvariant()) {
        throw 'Package Blender scene differs from the Model ABI manifest.'
    }
    return [ordered]@{
        abi = [string]$contract.abi
        contract_status = [string]$contract.status
        contract_file_sha256 = Get-Sha256 $modelContract
        contract_definition_sha256 = $contractDefinitionHash
        character_sha256 = $characterHash
        blender_sha256 = $blendHash
    }
}

function Write-DurableRuntimeEvidence {
    if ([string]::IsNullOrWhiteSpace($ReviewedBy) -or
        [string]::IsNullOrWhiteSpace($ReviewNote)) {
        throw 'Runtime evidence finalization requires a non-blank reviewer and review note.'
    }
    $sourcePath = (Resolve-Path -LiteralPath $FinalizeRunReport).Path
    if (-not (Test-Path -LiteralPath $sourcePath -PathType Leaf)) {
        throw "Runtime capture report not found: $sourcePath"
    }
    $outputPath = [IO.Path]::GetFullPath($DurableReport)
    $packageRoot = [IO.Path]::GetFullPath((Join-Path $repo 'extra_characters\Gengar'))
    $packagePrefix = $packageRoot + [IO.Path]::DirectorySeparatorChar
    if (-not $outputPath.StartsWith($packagePrefix, [StringComparison]::OrdinalIgnoreCase)) {
        throw "Durable runtime evidence must stay under $packageRoot; got $outputPath"
    }
    if ([IO.Path]::GetExtension($outputPath) -ine '.json') {
        throw 'Durable runtime evidence must be a JSON file.'
    }
    if ($outputPath -eq [IO.Path]::GetFullPath($modelContract)) {
        throw 'Durable runtime evidence must not overwrite the Model ABI manifest.'
    }
    if ($outputPath -eq $sourcePath) {
        throw 'Durable runtime evidence must not overwrite its raw capture report.'
    }

    $current = Get-CurrentModelAbiEvidence
    if ($current.contract_status -ne 'candidate') {
        throw 'Frozen runtime evidence is immutable; create an ABI revision instead.'
    }
    $raw = Get-Content -LiteralPath $sourcePath -Raw | ConvertFrom-Json
    if ($raw.schema -ne 'gengar-model-runtime-evidence-v1' -or
        $raw.evidence_kind -ne 'runtime_lifecycle') {
        throw 'The source is not a Gengar runtime lifecycle evidence report.'
    }
    if ($raw.character -ne 'Gengar' -or $raw.status -ne 'captured' -or
        $raw.manual_verdict -ne 'pending' -or
        -not [string]::IsNullOrEmpty([string]$raw.failure)) {
        throw 'Only a successful, pending Gengar capture report can be finalized.'
    }
    if (@($raw.covered_gates).Count -ne 0) {
        throw 'The raw capture report already claims runtime gate coverage.'
    }
    if ($raw.completed_through_stage -notin $stageOrder) {
        throw "Capture report has an invalid completed stage: $($raw.completed_through_stage)"
    }
    if ($raw.requested_through_stage -ne $raw.completed_through_stage) {
        throw 'Capture report did not complete its requested lifecycle stage.'
    }
    foreach ($field in @('abi','contract_definition_sha256','character_sha256','blender_sha256')) {
        if ([string]$raw.model_abi.$field -ne [string]$current.$field) {
            throw "Capture report Model ABI field '$field' is stale."
        }
    }
    foreach ($gate in @('input_delay_canonical','rom_hash_matched','css_model_detected','spawn_without_exception')) {
        if ($raw.automated_gates.$gate -ne $true) {
            throw "Capture report automated gate '$gate' is not passing."
        }
    }

    $approved = @($ApproveGate | Select-Object -Unique)
    if ($approved.Count -ne @($ApproveGate).Count) {
        throw 'Each approved runtime gate must be named exactly once.'
    }
    $normalizedGates = @()
    foreach ($knownGate in $runtimeGateMinimumStage.Keys) {
        if ($approved -icontains $knownGate) {
            $normalizedGates += $knownGate
            $minimumStage = $runtimeGateMinimumStage[$knownGate]
            if ([Array]::IndexOf($stageOrder, [string]$raw.completed_through_stage) -lt
                [Array]::IndexOf($stageOrder, $minimumStage)) {
                throw "Runtime gate '$knownGate' requires capture through $minimumStage."
            }
        }
    }
    if ($normalizedGates.Count -ne $approved.Count) {
        throw 'An approved runtime gate is not recognized by this evidence producer.'
    }

    $checkpointNames = @()
    foreach ($checkpoint in @($raw.checkpoints)) {
        if (-not (Test-Path -LiteralPath $checkpoint.path -PathType Leaf)) {
            throw "Runtime checkpoint is missing: $($checkpoint.path)"
        }
        $checkpointItem = Get-Item -LiteralPath $checkpoint.path
        if ($checkpointItem.Length -ne [int64]$checkpoint.bytes -or
            (Get-Sha256 $checkpoint.path) -ne ([string]$checkpoint.sha256).ToLowerInvariant()) {
            throw "Runtime checkpoint no longer matches its capture report: $($checkpoint.path)"
        }
        $checkpointNames += [string]$checkpoint.name
    }
    foreach ($requiredCheckpoint in @('css-gengar','spawn')) {
        if ($checkpointNames -notcontains $requiredCheckpoint) {
            throw "Runtime evidence is missing required checkpoint '$requiredCheckpoint'."
        }
    }
    if ($normalizedGates -contains 'runtime_lifecycle') {
        foreach ($requiredCheckpoint in @('damage-baseline','death-or-ko','respawn')) {
            if ($checkpointNames -notcontains $requiredCheckpoint) {
                throw "Lifecycle evidence is missing required checkpoint '$requiredCheckpoint'."
            }
        }
    }
    $mechanicalPoseGroups = [ordered]@{
        right_arm_runtime_mechanical = 'right_arm'
        right_leg_runtime_mechanical = 'right_leg'
        full_model_runtime_diagnostics = 'full_model'
    }
    $contract = Get-Content -LiteralPath $modelContract -Raw | ConvertFrom-Json
    foreach ($mechanicalGate in $mechanicalPoseGroups.Keys) {
        if ($normalizedGates -notcontains $mechanicalGate) { continue }
        $requiredCheckpointNames = @('taunt-bind-before','taunt-return-bind')
        $poseGroup = $mechanicalPoseGroups[$mechanicalGate]
        foreach ($pose in @($contract.qualification_poses.$poseGroup)) {
            if ([string]$pose.name -eq 'bind') { continue }
            $safePose = ([string]$pose.name -replace '[^A-Za-z0-9_-]', '-')
            $requiredCheckpointNames += "taunt-$safePose"
        }
        # The right-leg gate explicitly includes a crouch diagnostic, which is
        # represented in the full-model contract pose set rather than the
        # isolated right-leg endpoints.
        if ($mechanicalGate -eq 'right_leg_runtime_mechanical') {
            $requiredCheckpointNames += 'taunt-crouched_legs'
        }
        foreach ($requiredCheckpoint in $requiredCheckpointNames) {
            if ($checkpointNames -notcontains $requiredCheckpoint) {
                throw "Runtime gate '$mechanicalGate' is missing exact pose checkpoint '$requiredCheckpoint'."
            }
        }
    }

    $raw.covered_gates = @($normalizedGates)
    $raw.manual_verdict = $ManualVerdict
    $raw.model_abi = $current
    $raw | Add-Member -NotePropertyName source_capture_report_sha256 `
        -NotePropertyValue (Get-Sha256 $sourcePath) -Force
    $raw | Add-Member -NotePropertyName manual_review -NotePropertyValue ([ordered]@{
        reviewed_by = $ReviewedBy
        note = $ReviewNote
        explicitly_approved_gates = @($normalizedGates)
    }) -Force

    $parent = Split-Path -Parent $outputPath
    if (-not (Test-Path -LiteralPath $parent -PathType Container)) {
        New-Item -ItemType Directory -Force -Path $parent | Out-Null
    }
    $rendered = $raw | ConvertTo-Json -Depth 12
    [IO.File]::WriteAllText($outputPath, $rendered + "`n", [Text.UTF8Encoding]::new($false))
    Write-Output $outputPath
}

if ($PSCmdlet.ParameterSetName -eq 'Finalize') {
    Write-DurableRuntimeEvidence
    return
}

if (-not $RomPath) {
    throw 'Supply -RomPath for the exact fresh scoped-build ROM; no default ROM is trusted.'
}
if (-not $ExpectedRomSha256) {
    throw 'Supply -ExpectedRomSha256 from the same fresh scoped build before launching Project64.'
}
if (-not $FighterId) {
    throw 'Supply -FighterId from the same fresh scoped build before launching Project64.'
}
$AnimationTimelinePath = if ($AnimationTimelinePath) {
    $AnimationTimelinePath
} else {
    Join-Path $repo 'artifacts\gengar-model-v1\qualification\right_arm-taunt-timeline.json'
}
$throughIndex = -1
for ($stageIndex = 0; $stageIndex -lt $stageOrder.Count; $stageIndex++) {
    if ($stageOrder[$stageIndex] -ieq $ThroughStage) {
        $throughIndex = $stageIndex
        $ThroughStage = $stageOrder[$stageIndex]
        break
    }
}
if ($throughIndex -lt 0) { throw "Unsupported lifecycle stage: $ThroughStage" }
$startedUtc = [DateTime]::UtcNow

if (-not $EvidenceDirectory) {
    $stamp = Get-Date -Format 'yyyyMMdd-HHmmss'
    $EvidenceDirectory = Join-Path $repo "artifacts\gengar-model-v1\runtime-lifecycle\$stamp-$($ThroughStage.ToLowerInvariant())"
}
$evidence = [System.IO.Path]::GetFullPath($EvidenceDirectory)
New-Item -ItemType Directory -Force -Path $evidence | Out-Null
$reportPath = Join-Path $evidence 'run.json'

$script:checkpoints = @()
$script:inputs = @()
$script:notes = @()
$script:modelAbiEvidence = $null
$script:automatedGates = [ordered]@{
    css_model_detected = $false
    spawn_without_exception = $false
    input_delay_canonical = $false
    rom_hash_matched = $null
}

function Assert-Project64 {
    param([Parameter(Mandatory = $true)][string]$Stage)
    $instances = @(Get-Process Project64 -ErrorAction SilentlyContinue |
        Where-Object { $_.MainWindowHandle -ne [IntPtr]::Zero })
    if ($instances.Count -ne 1) {
        throw "Expected exactly one Project64 window at '$Stage'; found $($instances.Count)."
    }
    if (-not $instances[0].Responding) {
        throw "Project64 stopped responding at '$Stage'."
    }
    return $instances[0]
}

function Test-ExceptionScreen {
    param([Parameter(Mandatory = $true)][string]$ImagePath)
    Add-Type -AssemblyName System.Drawing
    $bitmap = [System.Drawing.Bitmap]::FromFile([System.IO.Path]::GetFullPath($ImagePath))
    try {
        $black = 0
        $white = 0
        $samples = 0
        for ($y = 75; $y -lt [Math]::Min(145, $bitmap.Height); $y += 2) {
            for ($x = 50; $x -lt [Math]::Min(595, $bitmap.Width); $x += 2) {
                $pixel = $bitmap.GetPixel($x, $y)
                $samples++
                if ($pixel.R -lt 20 -and $pixel.G -lt 20 -and $pixel.B -lt 20) { $black++ }
                if ($pixel.R -gt 210 -and $pixel.G -gt 210 -and $pixel.B -gt 210) { $white++ }
            }
        }
        return ($black -gt ($samples * 0.55) -and $white -gt 80)
    } finally {
        $bitmap.Dispose()
    }
}

function Add-Checkpoint {
    param(
        [Parameter(Mandatory = $true)][string]$Name,
        [Parameter(Mandatory = $true)][string]$Path,
        [Parameter(Mandatory = $true)][string]$Verdict,
        [string]$Detail,
        [switch]$RejectException
    )
    $resolved = [System.IO.Path]::GetFullPath($Path)
    if (-not (Test-Path -LiteralPath $resolved -PathType Leaf)) {
        throw "Checkpoint '$Name' was not created: $resolved"
    }
    $item = Get-Item -LiteralPath $resolved
    if ($item.Length -le 0) { throw "Checkpoint '$Name' is empty: $resolved" }
    if ($RejectException -and (Test-ExceptionScreen $resolved)) {
        throw "Checkpoint '$Name' resembles the Project64 exception screen: $resolved"
    }
    $script:checkpoints += [ordered]@{
        name = $Name
        path = $resolved
        sha256 = Get-Sha256 $resolved
        bytes = $item.Length
        captured_utc = $item.LastWriteTimeUtc.ToString('o')
        verdict = $Verdict
        detail = $Detail
    }
    Write-Output $resolved
}

function Capture-Checkpoint {
    param(
        [Parameter(Mandatory = $true)][string]$Name,
        [Parameter(Mandatory = $true)][string]$FileName,
        [string]$Verdict = 'manual-review-required',
        [string]$Detail
    )
    Assert-Project64 "capture $Name" | Out-Null
    $path = Join-Path $evidence $FileName
    & $capture $path | Out-Null
    Add-Checkpoint -Name $Name -Path $path -Verdict $Verdict -Detail $Detail -RejectException
}

function Press-N64 {
    param(
        [Parameter(Mandatory = $true)][string[]]$Button,
        [int]$HoldMilliseconds = 90,
        [int]$AfterMilliseconds = 250,
        [string]$Purpose = ''
    )
    Assert-Project64 "before $($Button -join '+')" | Out-Null
    $script:inputs += [ordered]@{
        utc = [DateTime]::UtcNow.ToString('o')
        buttons = @($Button)
        hold_milliseconds = $HoldMilliseconds
        purpose = $Purpose
    }
    & $control -Button $Button -HoldMilliseconds $HoldMilliseconds
    if ($AfterMilliseconds -gt 0) { Start-Sleep -Milliseconds $AfterMilliseconds }
    Assert-Project64 "after $($Button -join '+')" | Out-Null
}

function Capture-DuringHeldInput {
    param(
        [Parameter(Mandatory = $true)][string[]]$Button,
        [Parameter(Mandatory = $true)][int]$HoldMilliseconds,
        [Parameter(Mandatory = $true)][int]$CaptureDelayMilliseconds,
        [Parameter(Mandatory = $true)][string]$Name,
        [Parameter(Mandatory = $true)][string]$FileName,
        [Parameter(Mandatory = $true)][string]$Purpose,
        [string]$Detail
    )
    # Press-N64 has already loaded the repository's Project64Input type by the
    # time any held-input stage is reached. Use that same audited SendInput
    # implementation here so the key-up is protected by finally and the image
    # is captured synchronously while the button remains down.
    $path = Join-Path $evidence $FileName
    $bindings = @{
        Up = @{ Scan = 0x48; Extended = $true }
        Right = @{ Scan = 0x4D; Extended = $true }
        Z = @{ Scan = 0x2C; Extended = $false }
    }
    foreach ($name in $Button) {
        if (-not $bindings.ContainsKey($name)) { throw "Held-input binding is not declared for '$name'." }
    }
    $process = Assert-Project64 "before held $($Button -join '+')"
    if (-not ('Project64Input' -as [type])) {
        throw 'Project64Input was not loaded by the repository controller helper.'
    }
    [Project64Input]::FocusGameSurface($process.MainWindowHandle)
    Start-Sleep -Milliseconds 80
    if ((-not [Project64Input]::SetForegroundWindow($process.MainWindowHandle)) -and
        [Project64Input]::GetForegroundWindow() -ne $process.MainWindowHandle) {
        throw 'Windows refused to foreground Project64; held input was not sent.'
    }
    Start-Sleep -Milliseconds 80
    $script:inputs += [ordered]@{
        utc = [DateTime]::UtcNow.ToString('o')
        buttons = @($Button)
        hold_milliseconds = $HoldMilliseconds
        purpose = $Purpose
    }
    $clock = [System.Diagnostics.Stopwatch]::StartNew()
    try {
        foreach ($name in $Button) {
            $binding = $bindings[$name]
            [Project64Input]::SendScanCode($binding.Scan, $binding.Extended, $false)
        }
        Start-Sleep -Milliseconds $CaptureDelayMilliseconds
        & $capture $path | Out-Null
        $remaining = $HoldMilliseconds - [int]$clock.Elapsed.TotalMilliseconds
        if ($remaining -gt 0) { Start-Sleep -Milliseconds $remaining }
    } finally {
        $releaseButtons = @($Button)
        [Array]::Reverse($releaseButtons)
        foreach ($name in $releaseButtons) {
            $binding = $bindings[$name]
            [Project64Input]::SendScanCode($binding.Scan, $binding.Extended, $true)
        }
    }
    Assert-Project64 "after held $($Button -join '+')" | Out-Null
    Add-Checkpoint -Name $Name -Path $path -Verdict 'manual-review-required' -Detail $Detail -RejectException
}

function Write-RunReport {
    param(
        [Parameter(Mandatory = $true)][string]$Status,
        [string]$Failure
    )
    $romItem = $null
    $romHash = $null
    if (Test-Path -LiteralPath $RomPath -PathType Leaf) {
        $romItem = Get-Item -LiteralPath $RomPath
        $romHash = Get-Sha256 $RomPath
    }
    $emulator = @(Get-Process Project64 -ErrorAction SilentlyContinue |
        Where-Object { $_.MainWindowHandle -ne [IntPtr]::Zero } |
        Select-Object -First 1)
    $emulatorRecord = $null
    if ($emulator.Count -eq 1) {
        $emulatorRecord = [ordered]@{
            process_id = $emulator[0].Id
            start_time_utc = $emulator[0].StartTime.ToUniversalTime().ToString('o')
            window_title = $emulator[0].MainWindowTitle
            responding = $emulator[0].Responding
        }
    }
    $report = [ordered]@{
        schema = 'gengar-model-runtime-evidence-v1'
        schema_version = 1
        evidence_kind = 'runtime_lifecycle'
        covered_gates = @()
        completed_through_stage = if ($Status -eq 'captured') { $ThroughStage } else { $null }
        manual_verdict = 'pending'
        character = 'Gengar'
        requested_through_stage = $ThroughStage
        status = $Status
        failure = $Failure
        started_utc = $startedUtc.ToString('o')
        finished_utc = [DateTime]::UtcNow.ToString('o')
        fighter_id_from_fresh_build = $FighterId
        rom = if ($romItem) { [ordered]@{
            path = $romItem.FullName
            sha256 = $romHash
            bytes = $romItem.Length
            last_write_utc = $romItem.LastWriteTimeUtc.ToString('o')
        } } else { $null }
        input_delay = [ordered]@{
            working_path = $inputDelay
            canonical_path = $canonicalInputDelay
            working_sha256 = if (Test-Path -LiteralPath $inputDelay) { Get-Sha256 $inputDelay } else { $null }
            canonical_sha256 = if (Test-Path -LiteralPath $canonicalInputDelay) { Get-Sha256 $canonicalInputDelay } else { $null }
            matches = $script:automatedGates.input_delay_canonical
        }
        package_articulation_animation = if (Test-Path -LiteralPath $packageAnimation) { [ordered]@{
            path = $packageAnimation
            sha256 = Get-Sha256 $packageAnimation
        } } else { $null }
        model_abi = $script:modelAbiEvidence
        emulator = $emulatorRecord
        automated_gates = $script:automatedGates
        checkpoints = $script:checkpoints
        inputs = $script:inputs
        notes = $script:notes
        manual_review_required = @(
            'Idle: stable geometry, expected bind pose, no flicker or detached islands.',
            'Movement: displaced fighter and intact seams; screenshots do not prove continuous motion.',
            'Jump/fall: airborne ascent and descent with intact model and correct landing.',
            'Shield: shield visible while Z is held and centered on Gengar.',
            'Articulation: each named contract pose appears in order, returns to bind, and has no seam opening or unrelated-joint motion.',
            'Damage: P1 percent or damage state changes between baseline and an exposure capture.',
            'Death/respawn: P1 crosses a blast boundary, loses a stock, and reappears with intact geometry.'
        )
        limitations = @(
            'Only CSS model detection and exception-screen rejection are automated visual verdicts.',
            'A level-3 CPU supplies damage and can interrupt the diagnostic Taunt, so damage and articulation may need a clean rerun.',
            'Run-off death depends on the live fighter position and CPU interference; its screenshots require human confirmation.',
            'No OCR or game-memory instrumentation is used, so percent, stock loss, and respawn cannot be asserted from process state.'
        )
    }
    $report | ConvertTo-Json -Depth 10 | Set-Content -LiteralPath $reportPath -Encoding UTF8
    Write-Output $reportPath
}

try {
    foreach ($required in @(
        $control, $capture, $cssLauncher, $vsLauncher, $inputDelay,
        $canonicalInputDelay, $modelContract, $modelContractHelper, $packageCharacter, $packageBlend
    )) {
        if (-not (Test-Path -LiteralPath $required -PathType Leaf)) { throw "Required file not found: $required" }
    }
    $script:modelAbiEvidence = Get-CurrentModelAbiEvidence
    $resolvedRom = (Resolve-Path -LiteralPath $RomPath).Path
    $RomPath = $resolvedRom
    $workingDelayHash = Get-Sha256 $inputDelay
    $canonicalDelayHash = Get-Sha256 $canonicalInputDelay
    if ($workingDelayHash -ne $canonicalDelayHash) {
        throw 'src/InputDelay.asm does not match smashremix/src/InputDelay.asm; restore and rebuild before lifecycle validation.'
    }
    $script:automatedGates.input_delay_canonical = $true

    $actualRomHash = Get-Sha256 $RomPath
    $script:automatedGates.rom_hash_matched = ($actualRomHash -eq $ExpectedRomSha256.ToLowerInvariant())
    if (-not $script:automatedGates.rom_hash_matched) {
        throw "ROM SHA-256 mismatch: expected $($ExpectedRomSha256.ToLowerInvariant()), got $actualRomHash"
    }

    if ($throughIndex -eq 0) {
        $cssPath = Join-Path $evidence '00-css-gengar.png'
        & $cssLauncher -RomPath $RomPath -ScreenshotPath $cssPath -TimeoutSeconds ([Math]::Min($TimeoutSeconds, 180))
        Add-Checkpoint -Name 'css-gengar' -Path $cssPath -Verdict 'automated-pass' -Detail 'launch_gengar_css.ps1 detected Gengar in the live P1 panel.' | Out-Null
        $script:automatedGates.css_model_detected = $true
        Write-RunReport -Status 'captured' | Out-Null
        Write-Output "Lifecycle evidence: $evidence"
        return
    }

    $spawnPath = Join-Path $evidence '01-spawn.png'
    & $vsLauncher -RomPath $RomPath -TimeoutSeconds ([Math]::Min($TimeoutSeconds, 180)) -ScreenshotPath $spawnPath
    $defaultCssPath = Join-Path $repo 'artifacts\gengar-css-latest.png'
    if (-not (Test-Path -LiteralPath $defaultCssPath -PathType Leaf) -or
        (Get-Item -LiteralPath $defaultCssPath).LastWriteTimeUtc -lt $startedUtc.AddSeconds(-1)) {
        throw "The VS launcher did not create fresh CSS evidence: $defaultCssPath"
    }
    $cssPath = Join-Path $evidence '00-css-gengar.png'
    Copy-Item -LiteralPath $defaultCssPath -Destination $cssPath -Force
    Add-Checkpoint -Name 'css-gengar' -Path $cssPath -Verdict 'automated-pass' -Detail 'launch_gengar_css.ps1 detected Gengar in the live P1 panel.' | Out-Null
    Add-Checkpoint -Name 'spawn' -Path $spawnPath -Verdict 'automated-pass' -Detail 'launch_gengar_vs.ps1 reached a responsive VS match and rejected the known exception-screen signature.' -RejectException | Out-Null
    $script:automatedGates.css_model_detected = $true
    $script:automatedGates.spawn_without_exception = $true
    if ($throughIndex -eq 1) {
        Write-RunReport -Status 'captured' | Out-Null
        Write-Output "Lifecycle evidence: $evidence"
        return
    }

    Start-Sleep -Seconds 2
    Capture-Checkpoint -Name 'idle' -FileName '02-idle.png' -Detail 'Review the complete fighter at rest for stable geometry, bind pose, ownership seams, and flicker.' | Out-Null
    if ($throughIndex -eq 2) {
        Write-RunReport -Status 'captured' | Out-Null
        Write-Output "Lifecycle evidence: $evidence"
        return
    }

    Press-N64 -Button Left -HoldMilliseconds 300 -AfterMilliseconds 200 -Purpose 'walk/run left for displacement evidence'
    Capture-Checkpoint -Name 'movement-left' -FileName '03-movement-left.png' -Detail 'Compare against spawn/idle for a leftward displacement with intact geometry.' | Out-Null
    Press-N64 -Button Right -HoldMilliseconds 600 -AfterMilliseconds 200 -Purpose 'walk/run right through the starting position'
    Capture-Checkpoint -Name 'movement-right' -FileName '03-movement-right.png' -Detail 'Compare with the prior movement frame; exact distance is not an automated verdict.' | Out-Null
    if ($throughIndex -eq 3) {
        Write-RunReport -Status 'captured' | Out-Null
        Write-Output "Lifecycle evidence: $evidence"
        return
    }

    Capture-DuringHeldInput -Button Up -HoldMilliseconds 450 -CaptureDelayMilliseconds 0 `
        -Name 'jump-ascent' -FileName '04-jump-ascent.png' -Purpose 'jump and capture the early airborne state' `
        -Detail 'Review that Gengar is airborne and the model remains connected; capture occurs about 250 ms after Up begins.' | Out-Null
    Start-Sleep -Milliseconds 250
    Capture-Checkpoint -Name 'jump-fall' -FileName '04-jump-fall.png' -Detail 'Review a later airborne/falling state with intact geometry.' | Out-Null
    Start-Sleep -Milliseconds 850
    Capture-Checkpoint -Name 'jump-landed' -FileName '04-jump-landed.png' -Detail 'Review the post-jump landing/rest state.' | Out-Null
    if ($throughIndex -eq 4) {
        Write-RunReport -Status 'captured' | Out-Null
        Write-Output "Lifecycle evidence: $evidence"
        return
    }

    Capture-DuringHeldInput -Button Z -HoldMilliseconds 1800 -CaptureDelayMilliseconds 550 `
        -Name 'shield-held' -FileName '05-shield-held.png' -Purpose 'hold shield while capturing' `
        -Detail 'Review that the shield is visible during the held Z input and centered on Gengar.' | Out-Null
    if ($throughIndex -eq 5) {
        Write-RunReport -Status 'captured' | Out-Null
        Write-Output "Lifecycle evidence: $evidence"
        return
    }

    if (-not (Test-Path -LiteralPath $AnimationTimelinePath -PathType Leaf)) {
        throw "Articulation timeline not found: $AnimationTimelinePath"
    }
    if (-not (Test-Path -LiteralPath $packageAnimation -PathType Leaf)) {
        throw "Package articulation animation not found: $packageAnimation"
    }
    $timeline = Get-Content -LiteralPath $AnimationTimelinePath -Raw | ConvertFrom-Json
    $animationHash = Get-Sha256 $packageAnimation
    if (([string]$timeline.sha256).ToLowerInvariant() -ne $animationHash) {
        throw "Timeline/package articulation hash mismatch: timeline $($timeline.sha256), package $animationHash"
    }
    $poseEvents = @($timeline.events | Where-Object { $_.PSObject.Properties.Name -contains 'pose' })
    if ($poseEvents.Count -eq 0 -or [int]$timeline.fps -le 0) {
        throw "Timeline contains no pose events or valid frame rate: $AnimationTimelinePath"
    }
    $script:notes += "Articulation captures use timeline $([System.IO.Path]::GetFullPath($AnimationTimelinePath)) ($animationHash)."
    Capture-Checkpoint -Name 'taunt-bind-before' -FileName '06-taunt-bind-before.png' `
        -Detail 'Use this grounded pre-Taunt frame as the bind/neutral comparison for every peak and the final return frame.' | Out-Null
    Press-N64 -Button L -HoldMilliseconds 90 -AfterMilliseconds 0 -Purpose 'start package Taunt articulation diagnostic'
    $tauntClock = [System.Diagnostics.Stopwatch]::StartNew()
    $estimatedAnimationSecondsAtClockZero = 0.09
    $captureScriptLatencySeconds = 0.25
    $poseNumber = 0
    foreach ($event in $poseEvents) {
        $poseNumber++
        $midFrame = ([double]$event.peak_start_frame + [double]$event.peak_end_frame) / 2.0
        $targetCallSeconds = ($midFrame / [double]$timeline.fps) - $estimatedAnimationSecondsAtClockZero - $captureScriptLatencySeconds
        while ($tauntClock.Elapsed.TotalSeconds -lt $targetCallSeconds) {
            $remaining = $targetCallSeconds - $tauntClock.Elapsed.TotalSeconds
            Start-Sleep -Milliseconds ([Math]::Max(1, [Math]::Min(40, [int]($remaining * 1000))))
        }
        $safePose = ([string]$event.pose -replace '[^A-Za-z0-9_-]', '-')
        $fileName = ('06-taunt-{0:d2}-{1}.png' -f $poseNumber, $safePose)
        Capture-Checkpoint -Name "taunt-$($event.pose)" -FileName $fileName `
            -Detail "Timeline peak frames $($event.peak_start_frame)-$($event.peak_end_frame); review exact joint motion, closed seams, neutral non-target joints, and pose ordering." | Out-Null
    }
    $returnCallSeconds = ([double]$timeline.duration_seconds + 0.15) - $estimatedAnimationSecondsAtClockZero - $captureScriptLatencySeconds
    while ($tauntClock.Elapsed.TotalSeconds -lt $returnCallSeconds) {
        $remaining = $returnCallSeconds - $tauntClock.Elapsed.TotalSeconds
        Start-Sleep -Milliseconds ([Math]::Max(1, [Math]::Min(40, [int]($remaining * 1000))))
    }
    Capture-Checkpoint -Name 'taunt-return-bind' -FileName '06-taunt-return-bind.png' `
        -Detail 'Review that the complete model returned to bind/rest after the non-looping qualification timeline.' | Out-Null
    if ($throughIndex -eq 6) {
        Write-RunReport -Status 'captured' | Out-Null
        Write-Output "Lifecycle evidence: $evidence"
        return
    }

    Capture-Checkpoint -Name 'damage-baseline' -FileName '07-damage-baseline.png' `
        -Detail 'Use the P1 percent and fighter state as the damage comparison baseline.' | Out-Null
    Press-N64 -Button Right -HoldMilliseconds 700 -AfterMilliseconds 0 -Purpose 'move toward the level-3 CPU for damage exposure'
    foreach ($seconds in @(3, 4, 5)) {
        Start-Sleep -Seconds $seconds
        $index = [Array]::IndexOf(@(3, 4, 5), $seconds) + 1
        Capture-Checkpoint -Name "damage-exposure-$index" -FileName ("07-damage-exposure-{0:d2}.png" -f $index) `
            -Detail 'Compare P1 percent/state with damage-baseline. CPU contact is nondeterministic, so unchanged percent requires a clean rerun.' | Out-Null
    }
    $script:notes += 'Damage is a capture-only gate: confirm a P1 percent increase or visible damage state manually.'
    if ($throughIndex -eq 7) {
        Write-RunReport -Status 'captured' | Out-Null
        Write-Output "Lifecycle evidence: $evidence"
        return
    }

    Capture-DuringHeldInput -Button Right -HoldMilliseconds 5500 -CaptureDelayMilliseconds 2600 `
        -Name 'death-runoff' -FileName '08-death-runoff.png' -Purpose 'run off the right blast boundary without recovery input' `
        -Detail 'Review whether Gengar has left the stage and is falling; CPU interference can invalidate this attempt.' | Out-Null
    Start-Sleep -Seconds 2
    Capture-Checkpoint -Name 'death-or-ko' -FileName '08-death-or-ko.png' `
        -Detail 'Review for KO/stock loss. This is not inferred automatically.' | Out-Null
    Start-Sleep -Seconds 6
    Capture-Checkpoint -Name 'respawn' -FileName '09-respawn.png' `
        -Detail 'Review that P1 has respawned with the expected stock loss and an intact Gengar model.' | Out-Null
    $script:notes += 'Death/respawn is a capture-only gate; rerun if CPU contact or starting position prevented the right-edge fall.'

    Write-RunReport -Status 'captured' | Out-Null
    Write-Output "Lifecycle evidence: $evidence"
} catch {
    $failure = $_.Exception.Message
    try {
        $instances = @(Get-Process Project64 -ErrorAction SilentlyContinue |
            Where-Object { $_.MainWindowHandle -ne [IntPtr]::Zero })
        if ($instances.Count -eq 1 -and $instances[0].Responding) {
            $failurePath = Join-Path $evidence 'failure.png'
            & $capture $failurePath | Out-Null
            if (Test-Path -LiteralPath $failurePath -PathType Leaf) {
                $script:checkpoints += [ordered]@{
                    name = 'failure'
                    path = $failurePath
                    sha256 = Get-Sha256 $failurePath
                    bytes = (Get-Item -LiteralPath $failurePath).Length
                    captured_utc = (Get-Item -LiteralPath $failurePath).LastWriteTimeUtc.ToString('o')
                    verdict = 'diagnostic-only'
                    detail = $failure
                }
            }
        }
    } catch {
        $script:notes += "Could not capture failure diagnostic: $($_.Exception.Message)"
    }
    Write-RunReport -Status 'failed' -Failure $failure | Out-Null
    throw
} finally {
    if ($StopEmulatorOnExit) {
        Get-Process Project64 -ErrorAction SilentlyContinue | Stop-Process -Force
    }
}
