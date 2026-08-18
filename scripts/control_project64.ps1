param(
    [Parameter(Mandatory = $true, Position = 0)]
    [ValidateSet('Up','Down','Left','Right','Start','A','B','Z','L','R','CUp','CDown','CLeft','CRight')]
    [string[]]$Button,

    [int]$HoldMilliseconds = 90
)

$source = @'
using System;
using System.Runtime.InteropServices;

public static class Project64Input {
    [StructLayout(LayoutKind.Sequential)]
    private struct INPUT {
        public uint type;
        public InputUnion data;
    }

    // INPUT's union is as large as MOUSEINPUT (32 bytes on 64-bit Windows).
    [StructLayout(LayoutKind.Explicit, Size = 32)]
    private struct InputUnion {
        [FieldOffset(0)] public KEYBDINPUT keyboard;
    }

    [StructLayout(LayoutKind.Sequential)]
    private struct KEYBDINPUT {
        public ushort virtualKey;
        public ushort scanCode;
        public uint flags;
        public uint time;
        public UIntPtr extraInfo;
    }

    [DllImport("user32.dll", SetLastError = true)]
    private static extern uint SendInput(uint count, INPUT[] inputs, int size);

    [DllImport("user32.dll")]
    public static extern bool SetForegroundWindow(IntPtr window);

    [DllImport("user32.dll")]
    public static extern IntPtr GetForegroundWindow();

    [DllImport("user32.dll")]
    private static extern bool GetClientRect(IntPtr window, out RECT rect);

    [DllImport("user32.dll")]
    private static extern bool ClientToScreen(IntPtr window, ref POINT point);

    [DllImport("user32.dll")]
    private static extern bool SetCursorPos(int x, int y);

    [DllImport("user32.dll")]
    private static extern void mouse_event(uint flags, uint dx, uint dy, uint data, UIntPtr extraInfo);

    [StructLayout(LayoutKind.Sequential)]
    private struct RECT { public int left, top, right, bottom; }

    [StructLayout(LayoutKind.Sequential)]
    private struct POINT { public int x, y; }

    public static void FocusGameSurface(IntPtr window) {
        RECT rect;
        if (!GetClientRect(window, out rect))
            throw new System.ComponentModel.Win32Exception(Marshal.GetLastWin32Error(), "Could not read Project64 client bounds");
        // The emulated framebuffer begins below Project64's menu bar. Click well
        // inside it so DirectInput associates subsequent keys with the game.
        POINT point = new POINT {
            x = rect.left + ((rect.right - rect.left) / 2),
            y = rect.top + Math.Max(80, ((rect.bottom - rect.top) / 2))
        };
        if (!ClientToScreen(window, ref point))
            throw new System.ComponentModel.Win32Exception(Marshal.GetLastWin32Error(), "Could not locate Project64 render surface");
        if (!SetCursorPos(point.x, point.y))
            throw new System.ComponentModel.Win32Exception(Marshal.GetLastWin32Error(), "Could not move the pointer into Project64");
        mouse_event(0x0002, 0, 0, 0, UIntPtr.Zero);
        mouse_event(0x0004, 0, 0, 0, UIntPtr.Zero);
    }

    private const uint INPUT_KEYBOARD = 1;
    private const uint KEYEVENTF_EXTENDEDKEY = 0x0001;
    private const uint KEYEVENTF_SCANCODE = 0x0008;
    private const uint KEYEVENTF_KEYUP = 0x0002;

    public static void SendScanCode(ushort scanCode, bool extended, bool keyUp) {
        uint flags = KEYEVENTF_SCANCODE;
        if (extended) flags |= KEYEVENTF_EXTENDEDKEY;
        if (keyUp) flags |= KEYEVENTF_KEYUP;

        INPUT[] input = new INPUT[1];
        input[0].type = INPUT_KEYBOARD;
        input[0].data.keyboard.scanCode = scanCode;
        input[0].data.keyboard.flags = flags;
        if (SendInput(1, input, Marshal.SizeOf(typeof(INPUT))) != 1) {
            throw new System.ComponentModel.Win32Exception(Marshal.GetLastWin32Error());
        }
    }
}
'@

if (-not ('Project64Input' -as [type])) {
    Add-Type -TypeDefinition $source
}

$bindings = @{
    Up     = @{ Scan = 0x48; Extended = $true }
    Down   = @{ Scan = 0x50; Extended = $true }
    Left   = @{ Scan = 0x4B; Extended = $true }
    Right  = @{ Scan = 0x4D; Extended = $true }
    Start  = @{ Scan = 0x1C; Extended = $false }
    A      = @{ Scan = 0x2D; Extended = $false } # X
    B      = @{ Scan = 0x2E; Extended = $false } # C
    Z      = @{ Scan = 0x2C; Extended = $false } # Z
    L      = @{ Scan = 0x1E; Extended = $false } # A
    R      = @{ Scan = 0x1F; Extended = $false } # S
    CUp    = @{ Scan = 0x47; Extended = $true }  # Home
    CDown  = @{ Scan = 0x4F; Extended = $true }  # End
    CLeft  = @{ Scan = 0x51; Extended = $true }  # Page Down
    CRight = @{ Scan = 0x53; Extended = $true }  # Delete
}

$processes = @(Get-Process Project64 -ErrorAction Stop | Where-Object { $_.MainWindowHandle -ne [IntPtr]::Zero })
if ($processes.Count -ne 1) {
    throw "Expected exactly one Project64 window, found $($processes.Count). Stop all instances and relaunch cleanly."
}
$process = $processes[0]
if ($process.MainWindowHandle -eq [IntPtr]::Zero) {
    throw 'Project64 does not have a main window.'
}

if (-not $process.Responding) { throw 'Project64 is not responding; input was not sent.' }
[Project64Input]::FocusGameSurface($process.MainWindowHandle)
Start-Sleep -Milliseconds 80
if ((-not [Project64Input]::SetForegroundWindow($process.MainWindowHandle)) -and
    [Project64Input]::GetForegroundWindow() -ne $process.MainWindowHandle) {
    throw 'Windows refused to foreground Project64; input was not sent.'
}
Start-Sleep -Milliseconds 80
foreach ($name in $Button) {
    $binding = $bindings[$name]
    [Project64Input]::SendScanCode($binding.Scan, $binding.Extended, $false)
}
Start-Sleep -Milliseconds $HoldMilliseconds
foreach ($name in [array]($Button | Select-Object -Last $Button.Count)) {
    $binding = $bindings[$name]
    [Project64Input]::SendScanCode($binding.Scan, $binding.Extended, $true)
}
