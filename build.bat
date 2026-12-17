@echo off
setlocal
call "%~dp0tools\bootstrap.bat"
if errorlevel 1 (
    @echo %cmdcmdline%|find /i """%~f0""">nul && pause
    exit /b 1
)
set "APPDIR=%~dp0."

echo Running the Python script (the first run downloads Python and the dependencies)...
"%UV%" run --project "%APPDIR%" python "%~dp0character_appender.py" %*
if errorlevel 1 (
    echo Character appender exited due to an error. Check above messages for more information.
    @echo %cmdcmdline%|find /i """%~f0""">nul && pause
    exit /b 1
)

echo Running the patch...
"%UV%" run --project "%APPDIR%" python "%~dp0scripts\build_rom.py" "%~dp0smashremix\assembler\bass.exe"
if errorlevel 1 (
    echo(
    echo Patching Remix failed. Check output.log for in-depth information.
    @echo %cmdcmdline%|find /i """%~f0""">nul && pause
    exit /b 1
)

echo Generating RDB (PJ64KSE)...
"%UV%" run --project "%APPDIR%" python "%~dp0scripts\gen_rdb.py" > rdb.txt

echo Generating INI (RMG-K)...
"%UV%" run --project "%APPDIR%" python "%~dp0scripts\gen_ini.py" > ini.txt
