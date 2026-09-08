[CmdletBinding()]
param(
    [string]$InputRom,
    [string]$MirrorRom,
    [string]$EvidenceDirectory,
    [string]$DurableReport,
    [ValidateRange(30, 900)]
    [int]$TimeoutSeconds = 180,
    [switch]$PreflightOnly
)

$ErrorActionPreference = 'Stop'
Set-StrictMode -Version Latest

$repoRoot = [IO.Path]::GetFullPath((Join-Path $PSScriptRoot '..'))
$InputRom = if ($InputRom) { $InputRom } else { Join-Path $repoRoot 'ssb64asm_extra.z64' }
$MirrorRom = if ($MirrorRom) { $MirrorRom } else { Join-Path $repoRoot 'artifacts\goldeditor\gengar-model-v1-editor.z64' }
$EvidenceDirectory = if ($EvidenceDirectory) { $EvidenceDirectory } else { Join-Path $repoRoot 'artifacts\goldeditor\gengar-model-v1-validation' }
$disposableRoot = [IO.Path]::GetFullPath((Join-Path $repoRoot 'artifacts\goldeditor'))
$editorRoot = 'C:\Users\jack\Tools\GoldEditor43\full'
$editorExe = Join-Path $editorRoot 'runwaysetupeditor.exe'
$converterExe = Join-Path $editorRoot 'ObjToAn8.exe'
$editorIni = Join-Path $editorRoot 'geeditor.ini'
$expectedEditorHash = 'AFD076C77C5C4285182C72BD4AB4E99D77C3B3BEBD4F8F18EADFED2C0AF8D1C5'
$prepareScript = Join-Path $PSScriptRoot 'prepare_gengar_goldeditor_rom.py'
$modelContract = Join-Path $repoRoot 'extra_characters\Gengar\model-abi-v1.json'

function Resolve-FullPath {
    param([Parameter(Mandatory)][string]$Path)
    return [IO.Path]::GetFullPath($Path)
}

function Assert-UnderDisposableRoot {
    param(
        [Parameter(Mandatory)][string]$Path,
        [Parameter(Mandatory)][string]$Label
    )
    $full = Resolve-FullPath $Path
    $prefix = $disposableRoot.TrimEnd('\') + '\'
    if (-not $full.StartsWith($prefix, [StringComparison]::OrdinalIgnoreCase)) {
        throw "$Label must stay under the ignored disposable directory $disposableRoot; got $full"
    }
    return $full
}

if ([Environment]::OSVersion.Platform -ne [PlatformID]::Win32NT) {
    throw 'GoldenEditor validation requires an interactive Windows desktop.'
}
if (-not [Environment]::UserInteractive) {
    throw 'GoldenEditor validation requires an interactive Windows desktop session.'
}
foreach ($required in @($editorExe, $converterExe, $prepareScript, $modelContract)) {
    if (-not (Test-Path -LiteralPath $required -PathType Leaf)) {
        throw "Required GoldenEditor dependency is missing: $required"
    }
}

$durablePath = $null
if ($DurableReport) {
    if ($PreflightOnly) {
        throw '-DurableReport requires a completed GoldenEditor validation, not -PreflightOnly.'
    }
    $durablePath = Resolve-FullPath $DurableReport
    $packageRoot = Resolve-FullPath (Join-Path $repoRoot 'extra_characters\Gengar')
    $packagePrefix = $packageRoot + [IO.Path]::DirectorySeparatorChar
    if (-not $durablePath.StartsWith($packagePrefix, [StringComparison]::OrdinalIgnoreCase)) {
        throw "Durable GoldenEditor evidence must stay under $packageRoot; got $durablePath"
    }
    if ([IO.Path]::GetExtension($durablePath) -ine '.json') {
        throw 'Durable GoldenEditor evidence must be a JSON file.'
    }
    if ($durablePath -eq (Resolve-FullPath $modelContract)) {
        throw 'Durable GoldenEditor evidence must not overwrite the Model ABI manifest.'
    }
    $contract = Get-Content -LiteralPath $modelContract -Raw | ConvertFrom-Json
    if ($contract.status -ne 'candidate') {
        throw 'Frozen GoldenEditor evidence is immutable; create an ABI revision instead.'
    }
}

$editorHash = (Get-FileHash -LiteralPath $editorExe -Algorithm SHA256).Hash
$editorVersion = (Get-Item -LiteralPath $editorExe).VersionInfo.FileVersion
if ($editorHash -ne $expectedEditorHash) {
    throw "Unexpected GoldenEditor executable hash: $editorHash (expected $expectedEditorHash)"
}

$mirrorPath = Assert-UnderDisposableRoot -Path $MirrorRom -Label 'Mirror ROM'
$evidencePath = Assert-UnderDisposableRoot -Path $EvidenceDirectory -Label 'Evidence directory'

Write-Host "GoldenEditor executable: $editorExe"
Write-Host "GoldenEditor version:    $editorVersion"
Write-Host "GoldenEditor SHA-256:   $editorHash"
Write-Host "Disposable ROM:         $mirrorPath"
Write-Host "Evidence directory:     $evidencePath"

if ($PreflightOnly) {
    Write-Host 'Preflight passed; GoldenEditor was not launched and no ROM was created.'
    exit 0
}

if (-not (Test-Path -LiteralPath $InputRom -PathType Leaf)) {
    throw "Fresh scoped-build ROM is missing: $InputRom"
}

New-Item -ItemType Directory -Path $evidencePath -Force | Out-Null
$mirrorReport = Join-Path $evidencePath 'mirror-report.json'
$prepareLog = Join-Path $evidencePath 'prepare.log'

# Regenerate the disposable mirror on every run. The preparer refuses stale
# input ROMs and verifies that Captain's raw model slot contains the currently
# staged matched Gengar main/character pair.
$savedErrorPreference = $ErrorActionPreference
$ErrorActionPreference = 'Continue'
$prepareOutput = @(& python $prepareScript --input-rom (Resolve-FullPath $InputRom) --output-rom $mirrorPath --report $mirrorReport 2>&1)
$prepareExitCode = $LASTEXITCODE
$ErrorActionPreference = $savedErrorPreference
$prepareOutput | ForEach-Object { [string]$_ } | Tee-Object -FilePath $prepareLog | Out-Host
if ($prepareExitCode -ne 0) {
    throw "GoldenEditor mirror preparation failed with exit code $prepareExitCode. See $prepareLog"
}
if (-not (Test-Path -LiteralPath $mirrorReport -PathType Leaf)) {
    throw "Mirror preparer did not write its verification report: $mirrorReport"
}
$mirrorMetadata = Get-Content -LiteralPath $mirrorReport -Raw | ConvertFrom-Json
$actualMirrorHash = (Get-FileHash -LiteralPath $mirrorPath -Algorithm SHA256).Hash.ToLowerInvariant()
if ($actualMirrorHash -ne [string]$mirrorMetadata.output_rom_sha256) {
    throw 'Disposable mirror hash differs from the preparer report.'
}

if (-not ('GoldEditorNative' -as [type])) {
    Add-Type -TypeDefinition @'
using System;
using System.Collections.Generic;
using System.Runtime.InteropServices;
using System.Text;

public static class GoldEditorNative {
    public delegate bool EnumWindowsProc(IntPtr hwnd, IntPtr lParam);

    [StructLayout(LayoutKind.Sequential)]
    public struct RECT {
        public int Left;
        public int Top;
        public int Right;
        public int Bottom;
    }

    [DllImport("user32.dll")]
    public static extern bool EnumWindows(EnumWindowsProc callback, IntPtr lParam);

    [DllImport("user32.dll")]
    public static extern bool EnumChildWindows(IntPtr parent, EnumWindowsProc callback, IntPtr lParam);

    [DllImport("user32.dll")]
    public static extern uint GetWindowThreadProcessId(IntPtr hwnd, out uint processId);

    [DllImport("user32.dll", CharSet = CharSet.Unicode)]
    public static extern int GetWindowText(IntPtr hwnd, StringBuilder text, int maxCount);

    [DllImport("user32.dll")]
    public static extern int GetWindowTextLength(IntPtr hwnd);

    [DllImport("user32.dll")]
    public static extern int GetDlgCtrlID(IntPtr hwnd);

    [DllImport("user32.dll", CharSet = CharSet.Unicode)]
    public static extern IntPtr SendMessage(IntPtr hwnd, uint message, IntPtr wParam, IntPtr lParam);

    [DllImport("user32.dll", CharSet = CharSet.Unicode)]
    public static extern bool PostMessage(IntPtr hwnd, uint message, IntPtr wParam, IntPtr lParam);

    [DllImport("user32.dll", CharSet = CharSet.Unicode, EntryPoint = "SendMessageW")]
    public static extern IntPtr SendMessageString(IntPtr hwnd, uint message, IntPtr wParam, string lParam);

    [DllImport("user32.dll")]
    public static extern bool IsWindowVisible(IntPtr hwnd);

    [DllImport("user32.dll")]
    public static extern bool SetForegroundWindow(IntPtr hwnd);

    [DllImport("user32.dll")]
    public static extern bool SetWindowPos(IntPtr hwnd, IntPtr insertAfter, int x, int y, int cx, int cy, uint flags);

    [DllImport("user32.dll")]
    public static extern bool GetWindowRect(IntPtr hwnd, out RECT rect);

    public static IntPtr FindTopWindow(uint processId, string exactTitle) {
        IntPtr result = IntPtr.Zero;
        EnumWindows(delegate(IntPtr hwnd, IntPtr unused) {
            uint candidate;
            GetWindowThreadProcessId(hwnd, out candidate);
            if (candidate == processId && IsWindowVisible(hwnd) && WindowText(hwnd) == exactTitle) {
                result = hwnd;
                return false;
            }
            return true;
        }, IntPtr.Zero);
        return result;
    }

    public static string[] VisibleWindowTitles(uint processId) {
        List<string> titles = new List<string>();
        EnumWindows(delegate(IntPtr hwnd, IntPtr unused) {
            uint candidate;
            GetWindowThreadProcessId(hwnd, out candidate);
            if (candidate == processId && IsWindowVisible(hwnd)) {
                string title = WindowText(hwnd);
                if (!String.IsNullOrWhiteSpace(title)) titles.Add(title);
            }
            return true;
        }, IntPtr.Zero);
        return titles.ToArray();
    }

    public static IntPtr FindChildById(IntPtr parent, int controlId) {
        IntPtr result = IntPtr.Zero;
        EnumChildWindows(parent, delegate(IntPtr hwnd, IntPtr unused) {
            if (GetDlgCtrlID(hwnd) == controlId) {
                result = hwnd;
                return false;
            }
            return true;
        }, IntPtr.Zero);
        return result;
    }

    public static string WindowText(IntPtr hwnd) {
        int length = GetWindowTextLength(hwnd);
        StringBuilder text = new StringBuilder(Math.Max(length + 1, 4096));
        GetWindowText(hwnd, text, text.Capacity);
        return text.ToString();
    }
}
'@
}

$WM_COMMAND = 0x0111
$WM_CLOSE = 0x0010
$BM_CLICK = 0x00F5
$CB_FINDSTRINGEXACT = 0x0158
$CB_SETCURSEL = 0x014E
$CBN_SELCHANGE = 1
$SWP_NOSIZE = 0x0001
$SWP_NOZORDER = 0x0004

function Wait-TopWindow {
    param(
        [Parameter(Mandatory)][Diagnostics.Process]$Process,
        [Parameter(Mandatory)][string]$Title,
        [Parameter(Mandatory)][datetime]$Deadline
    )
    while ([DateTime]::UtcNow -lt $Deadline) {
        if ($Process.HasExited) {
            throw "GoldenEditor exited while waiting for '$Title'."
        }
        $window = [GoldEditorNative]::FindTopWindow([uint32]$Process.Id, $Title)
        if ($window -ne [IntPtr]::Zero) { return $window }
        Start-Sleep -Milliseconds 250
    }
    throw "Timed out waiting for GoldenEditor window '$Title'."
}

function Find-Control {
    param(
        [Parameter(Mandatory)][IntPtr]$Parent,
        [Parameter(Mandatory)][int]$ControlId,
        [Parameter(Mandatory)][string]$Description
    )
    $control = [GoldEditorNative]::FindChildById($Parent, $ControlId)
    if ($control -eq [IntPtr]::Zero) {
        throw "GoldenEditor control is missing: $Description (ID $ControlId)"
    }
    return $control
}

function Capture-Window {
    param(
        [Parameter(Mandatory)][IntPtr]$Window,
        [Parameter(Mandatory)][string]$Path
    )
    Add-Type -AssemblyName System.Drawing
    Add-Type -AssemblyName System.Windows.Forms
    [void][GoldEditorNative]::SetWindowPos(
        $Window, [IntPtr]::Zero, 0, 0, 0, 0, [uint32]($SWP_NOSIZE -bor $SWP_NOZORDER))
    [void][GoldEditorNative]::SetForegroundWindow($Window)
    Start-Sleep -Milliseconds 750
    $rect = New-Object GoldEditorNative+RECT
    if (-not [GoldEditorNative]::GetWindowRect($Window, [ref]$rect)) {
        throw 'Could not read the Model Editor window bounds.'
    }
    $screen = [Windows.Forms.SystemInformation]::VirtualScreen
    $left = [Math]::Max($rect.Left, $screen.Left)
    $top = [Math]::Max($rect.Top, $screen.Top)
    $right = [Math]::Min($rect.Right, $screen.Right)
    $bottom = [Math]::Min($rect.Bottom, $screen.Bottom)
    $width = $right - $left
    $height = $bottom - $top
    if ($width -le 0 -or $height -le 0) { throw 'Model Editor window is outside the visible desktop.' }
    $bitmap = New-Object Drawing.Bitmap $width, $height
    $graphics = [Drawing.Graphics]::FromImage($bitmap)
    try {
        $graphics.CopyFromScreen($left, $top, 0, 0, $bitmap.Size)
        $bitmap.Save($Path, [Drawing.Imaging.ImageFormat]::Png)
    }
    finally {
        $graphics.Dispose()
        $bitmap.Dispose()
    }
}

$editorProcess = $null
$existingEditors = @(Get-Process -Name 'runwaysetupeditor' -ErrorAction SilentlyContinue)
if ($existingEditors.Count -gt 0) {
    throw "Close the existing GoldenEditor process(es) before validation: $($existingEditors.Id -join ', ')"
}
$iniExisted = Test-Path -LiteralPath $editorIni -PathType Leaf
$iniBackup = Join-Path $evidencePath 'geeditor.before.ini'
if ($iniExisted) {
    Copy-Item -LiteralPath $editorIni -Destination $iniBackup -Force
}

try {
    # Do not automate the native file picker. GoldenEditor 4.4 has been observed
    # to terminate when automation accepts a ROM in that picker. The picker is
    # therefore the single explicit manual gate in this otherwise checked flow.
    $editorProcess = Start-Process -FilePath $editorExe -WorkingDirectory $editorRoot -PassThru
    $deadline = [DateTime]::UtcNow.AddSeconds($TimeoutSeconds)
    $mainWindow = Wait-TopWindow -Process $editorProcess -Title 'Super Smash Bros. Setup Editor' -Deadline $deadline
    [void][GoldEditorNative]::SendMessage($mainWindow, $WM_COMMAND, [IntPtr]33454, [IntPtr]::Zero)
    $modelWindow = Wait-TopWindow -Process $editorProcess -Title 'Edit Model' -Deadline $deadline

    $chooseRom = Find-Control -Parent $modelWindow -ControlId 1412 -Description 'Choose ROM'
    try { Set-Clipboard -Value $mirrorPath } catch { }
    if (-not [GoldEditorNative]::PostMessage($chooseRom, $BM_CLICK, [IntPtr]::Zero, [IntPtr]::Zero)) {
        throw 'Could not open GoldenEditor''s real Choose ROM picker.'
    }
    Write-Host ''
    Write-Host 'MANUAL GOLDENEDITOR GATE:' -ForegroundColor Yellow
    Write-Host '  The real Choose ROM picker is open. Its automation is intentionally disabled.'
    Write-Host '  Paste/select this exact disposable mirror and click Open:'
    Write-Host "  $mirrorPath" -ForegroundColor Cyan
    Write-Host '  The helper will detect the selected path and continue automatically.'

    $romTextControl = Find-Control -Parent $modelWindow -ControlId 1411 -Description 'ROM path'
    $selectedRom = ''
    while ([DateTime]::UtcNow -lt $deadline) {
        if ($editorProcess.HasExited) {
            throw @"
GoldenEditor exited in the Choose ROM picker. This is the documented legacy
picker failure; no automated retry is safe. Open the mirror manually in a new
GoldenEditor session and capture the Model Editor as a manual acceptance gate.
"@
        }
        $selectedRom = [GoldEditorNative]::WindowText($romTextControl)
        if ($selectedRom -and
            (Resolve-FullPath $selectedRom).Equals($mirrorPath, [StringComparison]::OrdinalIgnoreCase)) {
            break
        }
        Start-Sleep -Milliseconds 250
    }
    if (-not $selectedRom -or
        -not (Resolve-FullPath $selectedRom).Equals($mirrorPath, [StringComparison]::OrdinalIgnoreCase)) {
        throw "Timed out before the exact disposable mirror was selected in the real file picker."
    }

    $objectCombo = Find-Control -Parent $modelWindow -ControlId 1631 -Description 'character object'
    $captainIndex = [GoldEditorNative]::SendMessageString(
        $objectCombo, $CB_FINDSTRINGEXACT, [IntPtr](-1), 'Captain Falcon Character').ToInt32()
    if ($captainIndex -lt 0) { throw 'Captain Falcon Character is absent from the Model Editor.' }
    [void][GoldEditorNative]::SendMessage($objectCombo, $CB_SETCURSEL, [IntPtr]$captainIndex, [IntPtr]::Zero)
    $selectionCommand = ($CBN_SELCHANGE -shl 16) -bor 1631
    [void][GoldEditorNative]::SendMessage($modelWindow, $WM_COMMAND, [IntPtr]$selectionCommand, $objectCombo)
    $selectedObject = [GoldEditorNative]::WindowText($objectCombo)
    if ($selectedObject -ne 'Captain Falcon Character') {
        throw "Model Editor object selection is '$selectedObject', not Captain Falcon Character."
    }

    $editButton = Find-Control -Parent $modelWindow -ControlId 1630 -Description 'top-level Edit'
    if (-not [GoldEditorNative]::PostMessage($editButton, $BM_CLICK, [IntPtr]::Zero, [IntPtr]::Zero)) {
        throw 'Could not start GoldenEditor''s Captain/Gengar model parse.'
    }
    $modelPartsControl = Find-Control -Parent $modelWindow -ControlId 2915 -Description '# Model Parts'
    $animationPartsControl = Find-Control -Parent $modelWindow -ControlId 2913 -Description '# Anim Parts'
    $modelParts = ''
    $animationParts = ''
    while ([DateTime]::UtcNow -lt $deadline) {
        if ($editorProcess.HasExited) {
            throw 'GoldenEditor exited while parsing the mirrored Gengar model.'
        }
        $modelParts = [GoldEditorNative]::WindowText($modelPartsControl)
        $animationParts = [GoldEditorNative]::WindowText($animationPartsControl)
        if ($modelParts -match '^\d+$' -and [int]$modelParts -gt 0 -and
            $animationParts -match '^\d+$' -and [int]$animationParts -gt 0) {
            break
        }
        Start-Sleep -Milliseconds 250
    }
    if ($modelParts -notmatch '^\d+$' -or [int]$modelParts -le 0 -or
        $animationParts -notmatch '^\d+$' -or [int]$animationParts -le 0) {
        $titles = [GoldEditorNative]::VisibleWindowTitles([uint32]$editorProcess.Id) -join '; '
        throw "GoldenEditor did not populate model/animation part counts. Visible windows: $titles"
    }

    $screenshot = Join-Path $evidencePath 'captain-gengar-model-editor.png'
    Capture-Window -Window $modelWindow -Path $screenshot
    $evidence = [ordered]@{
        schema = 'gengar-model-goldeditor-evidence-v1'
        schema_version = 1
        evidence_kind = 'goldeneditor_validation'
        result = 'PASS'
        validated_at_utc = [DateTime]::UtcNow.ToString('o')
        manual_gate = 'native Choose ROM picker only'
        editor_executable = $editorExe
        editor_version = $editorVersion
        editor_sha256 = $editorHash.ToLowerInvariant()
        abi = [string]$mirrorMetadata.abi
        contract_sha256 = [string]$mirrorMetadata.contract_sha256
        contract_definition_sha256 = [string]$mirrorMetadata.contract_definition_sha256
        covered_gates = @('goldeneditor_model_intact')
        input_rom = (Resolve-FullPath $InputRom)
        mirror_rom = $mirrorPath
        mirror_rom_sha256 = $actualMirrorHash
        source_main_sha256 = [string]$mirrorMetadata.main_sha256
        source_character_sha256 = [string]$mirrorMetadata.character_sha256
        selected_object = $selectedObject
        model_parts = [int]$modelParts
        animation_parts = [int]$animationParts
        visible_windows = @([GoldEditorNative]::VisibleWindowTitles([uint32]$editorProcess.Id))
        screenshot = $screenshot
    }
    $renderedEvidence = ($evidence | ConvertTo-Json -Depth 5) + "`n"
    [IO.File]::WriteAllText(
        (Join-Path $evidencePath 'validation.json'),
        $renderedEvidence,
        [Text.UTF8Encoding]::new($false)
    )
    if ($durablePath) {
        $durableParent = Split-Path -Parent $durablePath
        if (-not (Test-Path -LiteralPath $durableParent -PathType Container)) {
            New-Item -ItemType Directory -Force -Path $durableParent | Out-Null
        }
        [IO.File]::WriteAllText($durablePath, $renderedEvidence, [Text.UTF8Encoding]::new($false))
    }
    Write-Host "GoldenEditor model parse passed: $modelParts model parts, $animationParts animation parts."
    Write-Host "Evidence: $screenshot"
    if ($durablePath) { Write-Host "Durable evidence: $durablePath" }
}
finally {
    if ($null -ne $editorProcess -and -not $editorProcess.HasExited) {
        try {
            [void][GoldEditorNative]::SendMessage($editorProcess.MainWindowHandle, $WM_CLOSE, [IntPtr]::Zero, [IntPtr]::Zero)
            if (-not $editorProcess.WaitForExit(5000)) {
                Stop-Process -Id $editorProcess.Id -Force -ErrorAction SilentlyContinue
                $editorProcess.WaitForExit(5000) | Out-Null
            }
        }
        catch { }
    }
    if ($iniExisted -and (Test-Path -LiteralPath $iniBackup -PathType Leaf)) {
        Copy-Item -LiteralPath $iniBackup -Destination $editorIni -Force
    }
    elseif (-not $iniExisted -and (Test-Path -LiteralPath $editorIni -PathType Leaf)) {
        Remove-Item -LiteralPath $editorIni -Force
    }
}
