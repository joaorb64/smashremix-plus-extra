param(
    [string]$RomPath = (Join-Path $PSScriptRoot '..\ssb64asm_extra.z64'),
    [string]$ScreenshotPath = (Join-Path $PSScriptRoot '..\artifacts\gengar-css-latest.png'),
    [switch]$KeepExisting,
    [ValidateRange(20, 180)]
    [int]$TimeoutSeconds = 45
)

$ErrorActionPreference = 'Stop'
$project64 = 'C:\Program Files (x86)\Project64 3.0\Project64.exe'
$control = Join-Path $PSScriptRoot 'control_project64.ps1'
$capture = Join-Path $PSScriptRoot 'capture_project64.ps1'
$resolvedRom = (Resolve-Path $RomPath).Path
$deadline = [DateTime]::UtcNow.AddSeconds($TimeoutSeconds)

function Assert-InTime {
    param([string]$Stage)
    $stabilizeUntil = [DateTime]::UtcNow.AddSeconds(3)
    do {
        if ([DateTime]::UtcNow -ge $deadline) { throw "Timed out after $TimeoutSeconds seconds at stage '$Stage'." }
        $instances = @(Get-Process Project64 -ErrorAction SilentlyContinue | Where-Object { $_.MainWindowHandle -ne [IntPtr]::Zero })
        if ($instances.Count -eq 1) { break }
        Start-Sleep -Milliseconds 100
    } while ([DateTime]::UtcNow -lt $stabilizeUntil)
    if ($instances.Count -ne 1) { throw "Expected one Project64 window at stage '$Stage'; found $($instances.Count)." }
    if (-not $instances[0].Responding) { throw "Project64 stopped responding at stage '$Stage'." }
}

function Press-N64 {
    param([string[]]$Button, [int]$Hold = 90, [int]$After = 250)
    Assert-InTime "before $($Button -join '+')"
    & $control -Button $Button -HoldMilliseconds $Hold
    Start-Sleep -Milliseconds $After
    Assert-InTime "after $($Button -join '+')"
}

function Test-GengarPanel {
    param([string]$ImagePath)
    Add-Type -AssemblyName System.Drawing
    $bitmap = [System.Drawing.Bitmap]::FromFile([System.IO.Path]::GetFullPath($ImagePath))
    try {
        $purple = 0
        # Both the old blockout and the smaller Stadium 2 mesh produce a dense
        # dark-purple cluster here; Dedede, Goemon and an empty panel do not.
        for ($y = 280; $y -lt 445; $y += 2) {
            for ($x = 45; $x -lt 185; $x += 2) {
                $pixel = $bitmap.GetPixel($x, $y)
                if ($pixel.R -ge 25 -and $pixel.R -le 120 -and
                    $pixel.G -lt 55 -and $pixel.B -ge 55 -and
                    $pixel.B -gt ($pixel.G * 1.5)) { $purple++ }
            }
        }
        # The rotating Stadium model falls as low as ~100 samples edge-on.
        return $purple -gt 80
    } finally {
        $bitmap.Dispose()
    }
}

if (-not $KeepExisting) {
    # Only terminate the emulator executable used by this harness. Orphaned
    # Project64 instances otherwise steal controller focus unpredictably.
    Get-Process Project64 -ErrorAction SilentlyContinue | Stop-Process -Force
    Start-Sleep -Milliseconds 700
    $launched = Start-Process -FilePath $project64 -ArgumentList ('"' + $resolvedRom + '"') -WindowStyle Normal -PassThru
    do {
        Start-Sleep -Milliseconds 250
        $launched.Refresh()
        if ($launched.HasExited) { throw "Project64 exited during launch (exit code $($launched.ExitCode))." }
    } until (($launched.MainWindowHandle -ne [IntPtr]::Zero -and $launched.Responding) -or [DateTime]::UtcNow -ge $deadline)
    Assert-InTime 'launch'

    # Boot reaches PRESS START after the logo animation. The first Start shows
    # the Remix notice; the second advances to Mode Select. control_project64
    # explicitly clicks the render surface before every DirectInput key pulse.
    Start-Sleep -Seconds 8
    Press-N64 Start -After 5000
    Press-N64 Start -After 3000

    # Mode Select -> VS Mode -> VS Start -> Character Select.
    Press-N64 Down,Left -Hold 90 -After 500
    Press-N64 A -After 2000
    Press-N64 A -After 3000
}

# Grab P1's token and move through deterministic CSS coordinates to the first
# bonus slot. Focused Gengar test builds insert Gengar in that slot.
Press-N64 A -After 300
Press-N64 Up -Hold 180
Press-N64 Left -Hold 25
Press-N64 Up -Hold 35
# A one-millisecond pulse can fall between N64 input polls. Twelve milliseconds
# is still short enough for one CSS step but is consistently sampled.
Press-N64 Left -Hold 12
Press-N64 Left -Hold 12
# The route finishes just below the narrow bonus bookend. Move into its center;
# this also normalizes minor frame-poll differences from the preceding pulses.
Press-N64 Up -Hold 24
$probe = Join-Path ([System.IO.Path]::GetDirectoryName([System.IO.Path]::GetFullPath($ScreenshotPath))) 'gengar-css-probe.png'
$found = $false
foreach ($direction in @('Left', 'Left', 'Right')) {
    Assert-InTime 'Gengar probe'
    Press-N64 $direction -Hold 5 -After 900
    & $capture $probe | Out-Null
    if (Test-GengarPanel $probe) { $found = $true; break }
}
if (-not $found) {
    & $capture $ScreenshotPath | Out-Null
    throw "Reached the expected CSS route but could not verify Gengar. Diagnostic: $([System.IO.Path]::GetFullPath($ScreenshotPath)). Stop and inspect this image; do not continue blind input."
}
Start-Sleep -Milliseconds 1500

$process = Get-Process Project64 -ErrorAction Stop | Select-Object -First 1
if (-not $process.Responding) { throw 'Project64 stopped responding while loading Gengar.' }
& $capture $ScreenshotPath | Out-Null
Write-Output ([System.IO.Path]::GetFullPath($ScreenshotPath))
