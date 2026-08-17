param(
    [string]$RomPath = (Join-Path $PSScriptRoot '..\ssb64asm_extra.z64'),
    [ValidateRange(30, 180)]
    [int]$TimeoutSeconds = 75,
    [string]$ScreenshotPath = (Join-Path $PSScriptRoot '..\artifacts\gengar-vs-match.png')
)

$ErrorActionPreference = 'Stop'
$control = Join-Path $PSScriptRoot 'control_project64.ps1'
$capture = Join-Path $PSScriptRoot 'capture_project64.ps1'
$css = Join-Path $PSScriptRoot 'launch_gengar_css.ps1'
$deadline = [DateTime]::UtcNow.AddSeconds($TimeoutSeconds)

function Assert-Project64 {
    param([string]$Stage)
    if ([DateTime]::UtcNow -ge $deadline) { throw "Timed out at '$Stage'." }
    $instances = @(Get-Process Project64 -ErrorAction SilentlyContinue |
        Where-Object { $_.MainWindowHandle -ne [IntPtr]::Zero })
    if ($instances.Count -ne 1) {
        throw "Expected one Project64 window at '$Stage'; found $($instances.Count)."
    }
    if (-not $instances[0].Responding) { throw "Project64 stopped responding at '$Stage'." }
}

function Press-N64 {
    param([string[]]$Button, [int]$Hold = 90, [int]$After = 250)
    Assert-Project64 "before $($Button -join '+')"
    & $control -Button $Button -HoldMilliseconds $Hold
    Start-Sleep -Milliseconds $After
    Assert-Project64 "after $($Button -join '+')"
}

function Test-ExceptionScreen {
    param([string]$ImagePath)
    Add-Type -AssemblyName System.Drawing
    $bitmap = [System.Drawing.Bitmap]::FromFile($ImagePath)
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

# Route to bonus index zero and refuse to proceed until the live CSS capture
# contains Gengar's dense purple model cluster.
& $css -RomPath $RomPath -TimeoutSeconds ([Math]::Min($TimeoutSeconds, 60))

# Confirm Gengar as P1, then move P1's hand to P2's N/A panel and enable the
# default level-3 CPU fighter.
Press-N64 A -After 500
Press-N64 Down -Hold 300 -After 200
Press-N64 Right -Hold 300 -After 200
Press-N64 Up -Hold 180 -After 500
# The glove's click hotspot is above its 1P badge; settle it into the narrow
# N/A button before clicking.
Press-N64 Down -Hold 35 -After 300
Press-N64 A -After 1000

# Enter stage select, accept the deterministic default (Peach's Castle), and
# wait long enough for both fighters to spawn before declaring success.
Press-N64 Start -After 2500
Press-N64 A -After 8000
Assert-Project64 'VS fighter spawn'

$directory = Split-Path -Parent ([System.IO.Path]::GetFullPath($ScreenshotPath))
New-Item -ItemType Directory -Force -Path $directory | Out-Null
& $capture ([System.IO.Path]::GetFullPath($ScreenshotPath)) | Out-Null
if (Test-ExceptionScreen ([System.IO.Path]::GetFullPath($ScreenshotPath))) {
    throw "The game reached its exception screen after fighter spawn. Diagnostic: $([System.IO.Path]::GetFullPath($ScreenshotPath))"
}
Write-Output ([System.IO.Path]::GetFullPath($ScreenshotPath))
