@echo off
setlocal
REM =====================================================================
REM  Build the stand-alone Windows version of Longstone.
REM  Run from Anaconda Prompt, inside the longstone environment:
REM      conda activate longstone
REM      build_windows.bat
REM  Output goes to %USERPROFILE%\Longstone_build (outside Google Drive):
REM      dist\Longstone\Longstone.exe               the application folder
REM      dist\Longstone\Create desktop shortcut.bat
REM      Longstone_1.0.0_Setup.exe              installer (only if Inno Setup 6 is installed)
REM =====================================================================
cd /d "%~dp0"
set OUT=%USERPROFILE%\Longstone_build

echo [1/3] Running tests...
python -m pytest -q || (echo Tests failed - not building. & exit /b 1)

echo [2/3] Building application folder (takes a few minutes)...
REM Build with a clean PATH so no DLLs from other Python/Qt installs (e.g. base Anaconda) are bundled
set "PATH=%CONDA_PREFIX%;%CONDA_PREFIX%\Library\bin;%CONDA_PREFIX%\Scripts;%SystemRoot%\System32;%SystemRoot%"
pyinstaller --noconfirm --clean --distpath "%OUT%\dist" --workpath "%OUT%\work" longstone.spec || (echo PyInstaller failed. & exit /b 1)
copy /y "windows\Create_Desktop_Shortcut.ps1" "%OUT%\dist\Longstone\" >nul
copy /y "windows\Create desktop shortcut.bat" "%OUT%\dist\Longstone\" >nul
REM The work folder holds an intermediate Longstone.exe that cannot run on its own; remove it to avoid confusion
rmdir /s /q "%OUT%\work"

echo [3/3] Installer...
set ISCC=
if exist "%ProgramFiles(x86)%\Inno Setup 6\ISCC.exe" set ISCC=%ProgramFiles(x86)%\Inno Setup 6\ISCC.exe
if exist "%LOCALAPPDATA%\Programs\Inno Setup 6\ISCC.exe" set ISCC=%LOCALAPPDATA%\Programs\Inno Setup 6\ISCC.exe
if defined ISCC (
    "%ISCC%" /Q /DDistDir="%OUT%\dist\Longstone" /O"%OUT%" "windows\Longstone_installer.iss" && echo Installer: %OUT%\Longstone_1.0.0_Setup.exe
) else (
    echo Inno Setup 6 not found - skipping the installer. The app folder is ready to use.
)

echo.
echo Done. Test it by double-clicking %OUT%\dist\Longstone\Longstone.exe
explorer "%OUT%\dist\Longstone"
endlocal
