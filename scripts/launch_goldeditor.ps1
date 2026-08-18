[CmdletBinding()]
param(
    [string]$EditorRoot,
    [switch]$CheckOnly
)

$ErrorActionPreference = 'Stop'

function Find-GoldEditorRoot {
    param([string]$RequestedRoot)

    $candidates = [System.Collections.Generic.List[string]]::new()
    if ($RequestedRoot) {
        $candidates.Add($RequestedRoot)
    }
    if ($env:GOLD_EDITOR_HOME) {
        $candidates.Add($env:GOLD_EDITOR_HOME)
    }

    $profileRoot = [Environment]::GetFolderPath('UserProfile')
    $candidates.Add((Join-Path $profileRoot 'Tools\GoldEditor43\full'))
    $candidates.Add((Join-Path $profileRoot 'Tools\GoldEditor43'))

    foreach ($candidate in $candidates) {
        if (-not $candidate) { continue }
        $resolved = Resolve-Path -LiteralPath $candidate -ErrorAction SilentlyContinue
        if (-not $resolved) { continue }

        $path = $resolved.Path
        if (Test-Path -LiteralPath (Join-Path $path 'runwaysetupeditor.exe')) {
            return $path
        }
        $full = Join-Path $path 'full'
        if (Test-Path -LiteralPath (Join-Path $full 'runwaysetupeditor.exe')) {
            return $full
        }
    }

    throw @'
GoldEditor was not found. Its executable is named runwaysetupeditor.exe (not
GoldenEditor.exe). Install/extract the complete package, then pass -EditorRoot
or set GOLD_EDITOR_HOME to the directory containing runwaysetupeditor.exe.
'@
}

$root = Find-GoldEditorRoot -RequestedRoot $EditorRoot
$exe = Join-Path $root 'runwaysetupeditor.exe'
$converter = Join-Path $root 'ObjToAn8.exe'
$ini = Join-Path $root 'geeditor.ini'

if (-not (Test-Path -LiteralPath $converter)) {
    throw "Incomplete GoldEditor directory: missing $converter. Use the package's full directory."
}

$version = (Get-Item -LiteralPath $exe).VersionInfo.FileVersion
$hash = (Get-FileHash -LiteralPath $exe -Algorithm SHA256).Hash
Write-Host "GoldEditor executable: $exe"
Write-Host "Working directory:     $root"
Write-Host "File version:          $version"
Write-Host "SHA-256:               $hash"
Write-Host "Configuration:         $ini"

if ($CheckOnly) {
    Write-Host 'Check complete; GoldEditor was not launched.'
    exit 0
}

# This legacy application resolves helpers and resources relative to its
# working directory. Starting the right EXE from the repository is not enough.
$process = Start-Process -FilePath $exe -WorkingDirectory $root -PassThru
Write-Host "Started GoldEditor (PID $($process.Id))."
