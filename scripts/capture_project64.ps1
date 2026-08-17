param(
    [Parameter(Mandatory = $true, Position = 0)]
    [string]$OutputPath
)

Add-Type -AssemblyName System.Drawing
$source = @'
using System;
using System.Runtime.InteropServices;
public static class Project64CaptureWindow {
    [StructLayout(LayoutKind.Sequential)]
    public struct RECT { public int Left, Top, Right, Bottom; }
    [DllImport("user32.dll")] public static extern bool GetWindowRect(IntPtr hWnd, out RECT rect);
    [DllImport("user32.dll")] public static extern bool SetForegroundWindow(IntPtr hWnd);
}
'@
if (-not ('Project64CaptureWindow' -as [type])) { Add-Type -TypeDefinition $source }

$process = Get-Process Project64 -ErrorAction Stop | Select-Object -First 1
[Project64CaptureWindow]::SetForegroundWindow($process.MainWindowHandle) | Out-Null
Start-Sleep -Milliseconds 250
$rect = New-Object Project64CaptureWindow+RECT
if (-not [Project64CaptureWindow]::GetWindowRect($process.MainWindowHandle, [ref]$rect)) {
    throw 'Could not read the Project64 window bounds.'
}
$width = $rect.Right - $rect.Left
$height = $rect.Bottom - $rect.Top
$bitmap = New-Object System.Drawing.Bitmap $width, $height
$graphics = [System.Drawing.Graphics]::FromImage($bitmap)
try {
    $graphics.CopyFromScreen($rect.Left, $rect.Top, 0, 0, $bitmap.Size)
    $resolved = [System.IO.Path]::GetFullPath($OutputPath)
    $directory = [System.IO.Path]::GetDirectoryName($resolved)
    [System.IO.Directory]::CreateDirectory($directory) | Out-Null
    $bitmap.Save($resolved, [System.Drawing.Imaging.ImageFormat]::Png)
    Write-Output $resolved
} finally {
    $graphics.Dispose()
    $bitmap.Dispose()
}
