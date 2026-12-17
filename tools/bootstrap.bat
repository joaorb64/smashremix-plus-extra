@echo off
REM Sets %UV% to a working uv.exe, downloading it into appender\.tools if needed.
REM uv then downloads its own Python and the packages on first use, so
REM nothing needs to be installed on the machine. Call with: call "%~dp0tools\bootstrap.bat"
set "ROOT=%~dp0.."
set "TOOLS=%ROOT%\.tools"
set "UV=%TOOLS%\uv.exe"
set "UV_PYTHON_INSTALL_DIR=%TOOLS%\python"
set "UV_PROJECT_ENVIRONMENT=%ROOT%\.venv"

if exist "%UV%" exit /b 0

where uv >nul 2>&1
if not errorlevel 1 (
    for /f "delims=" %%I in ('where uv') do (
        set "UV=%%I"
        exit /b 0
    )
)

set "ARCH=x86_64"
if /i "%PROCESSOR_ARCHITECTURE%"=="ARM64" set "ARCH=aarch64"
set "URL=https://github.com/astral-sh/uv/releases/latest/download/uv-%ARCH%-pc-windows-msvc.zip"

echo Downloading uv (Python manager) from %URL% ...
if not exist "%TOOLS%" mkdir "%TOOLS%"
powershell -NoProfile -ExecutionPolicy Bypass -Command "$ProgressPreference='SilentlyContinue'; [Net.ServicePointManager]::SecurityProtocol=[Net.SecurityProtocolType]::Tls12; Invoke-WebRequest -UseBasicParsing -Uri '%URL%' -OutFile '%TOOLS%\uv.zip'; Expand-Archive -Force -Path '%TOOLS%\uv.zip' -DestinationPath '%TOOLS%'; Remove-Item '%TOOLS%\uv.zip'"
if not exist "%UV%" (
    echo Failed to download uv. Check your internet connection, or install it manually from https://docs.astral.sh/uv/ and try again.
    exit /b 1
)
exit /b 0
