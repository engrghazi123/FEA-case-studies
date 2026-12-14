@echo off
REM Case21_RingStiffenedCylinder - pictures from the .odb files (Abaqus/CAE without the window). No new analysis. About 1-3 minutes.
cd /d "%~dp0"
set ABQ="C:\SIMULIA\Commands\abq2024hf9.bat"
if not exist %ABQ% set ABQ="C:\SIMULIA\Commands\abq2024.bat"
if not exist %ABQ% (
  echo Abaqus 2024 not found in C:\SIMULIA\Commands
  pause
  exit /b 1
)
call %ABQ% cae noGUI=make_pictures.py -- S23
echo.
echo Finished. Pictures and log in figures\  (tell Claude when done)
pause
