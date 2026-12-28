@echo off
REM Launch Longstone from its conda environment.
REM Edit CONDA_ROOT if Anaconda is installed elsewhere.
set CONDA_ROOT=%USERPROFILE%\anaconda3
call "%CONDA_ROOT%\Scripts\activate.bat" longstone
cd /d "%~dp0"
python -m longstone
if errorlevel 1 pause
