[CmdletBinding()]
param(
    [Parameter(Mandatory = $true, Position = 0)]
    [ValidateSet('launch','stop','status','capture','input')]
    [string]$Command,
    [ValidateSet('Up','Down','Left','Right','Start','A','B','Z','L','R','CUp','CDown','CLeft','CRight')]
    [string[]]$Button,
    [int]$HoldMilliseconds = 90,
    [string]$Name = 'project64',
    [string]$Emulator = 'C:\Program Files (x86)\Project64 3.0\Project64.exe',
    [string]$Rom
)

$ErrorActionPreference = 'Stop'
$repo = (Resolve-Path (Join-Path $PSScriptRoot '..\..\..\..')).Path
if (-not $Rom) { $Rom = Join-Path $repo 'ssb64asm_extra.z64' }

if ($Command -eq 'stop') {
    Get-Process Project64 -ErrorAction SilentlyContinue | Stop-Process -Force
    return
}
if ($Command -eq 'status') {
    Get-Process Project64 -ErrorAction SilentlyContinue |
        Select-Object Id, StartTime, MainWindowTitle, Responding
    return
}
if ($Command -eq 'launch') {
    if (-not (Test-Path -LiteralPath $Emulator -PathType Leaf)) { throw "Project64 not found: $Emulator" }
    if (-not (Test-Path -LiteralPath $Rom -PathType Leaf)) { throw "ROM not found: $Rom" }
    Get-Process Project64 -ErrorAction SilentlyContinue | Stop-Process -Force
    Start-Sleep -Milliseconds 500
    Start-Process -FilePath $Emulator -ArgumentList $Rom | Out-Null
    return
}

$process = Get-Process Project64 -ErrorAction Stop | Select-Object -First 1
if ($process.MainWindowHandle -eq [IntPtr]::Zero) { throw 'Project64 has no main window.' }

if ($Command -eq 'input') {
    if (-not $Button) { throw '-Button is required for input.' }
    & (Join-Path $repo 'scripts\control_project64.ps1') -Button $Button -HoldMilliseconds $HoldMilliseconds
    return
}

if ($Command -eq 'capture') {
    Add-Type -AssemblyName System.Drawing
    if (-not ('Project64Capture' -as [type])) {
        Add-Type @'
using System;
using System.Runtime.InteropServices;
public static class Project64Capture {
    [DllImport("user32.dll")]
    public static extern bool GetWindowRect(IntPtr hWnd, out Rect rect);
    public struct Rect { public int Left, Top, Right, Bottom; }
}
'@
    }
    $rect = New-Object Project64Capture+Rect
    [Project64Capture]::GetWindowRect($process.MainWindowHandle, [ref]$rect) | Out-Null
    $width = $rect.Right - $rect.Left
    $height = $rect.Bottom - $rect.Top
    if ($width -le 0 -or $height -le 0) { throw 'Project64 window has invalid dimensions.' }
    $directory = Join-Path $repo 'build\emulator-control'
    New-Item -ItemType Directory -Force -Path $directory | Out-Null
    $path = Join-Path $directory "$Name.png"
    $bitmap = New-Object Drawing.Bitmap $width, $height
    $graphics = [Drawing.Graphics]::FromImage($bitmap)
    try {
        $graphics.CopyFromScreen($rect.Left, $rect.Top, 0, 0, $bitmap.Size)
        $bitmap.Save($path)
    } finally {
        $graphics.Dispose()
        $bitmap.Dispose()
    }
    Get-Item -LiteralPath $path
}
