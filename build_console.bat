@echo off
REM Builds the version for real N64 consoles (under 64 MiB). build.bat builds the one for emulators.
call "%~dp0build.bat" --profile console %*
if errorlevel 1 (
    @echo %cmdcmdline%|find /i """%~f0""">nul && pause
    exit /b 1
)
