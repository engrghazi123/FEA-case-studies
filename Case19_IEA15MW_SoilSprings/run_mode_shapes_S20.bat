@echo off
REM Case 19 - reads the first mode shape along the tower and monopile from the .odb files (no new analysis, about 1-2 minutes).
cd /d "%~dp0"
set ABQ="C:\SIMULIA\Commands\abq2024hf9.bat"
if not exist %ABQ% set ABQ="C:\SIMULIA\Commands\abq2024.bat"
if not exist %ABQ% (
  echo Abaqus 2024 not found in C:\SIMULIA\Commands
  pause
  exit /b 1
)
call %ABQ% python read_mode_shapes.py
echo.
echo Finished. Log: results_soil\mode_shapes_log.txt  (tell Claude when done)
pause
