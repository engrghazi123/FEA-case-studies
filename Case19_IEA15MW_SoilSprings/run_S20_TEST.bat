@echo off
REM Case 19 (S20) - QUICK TEST on the server: ONE frequency run (clamped at the seabed; must repeat Case 03: 0.1792 Hz).
REM 4 cores, a few minutes. Runs with "abaqus python": no Abaqus/CAE needed. Results: results_soil\run_log.txt
cd /d "%~dp0"
set ABQ="C:\SIMULIA\Commands\abq2024hf9.bat"
if not exist %ABQ% set ABQ="C:\SIMULIA\Commands\abq2024.bat"
if not exist %ABQ% (
  echo Abaqus 2024 not found in C:\SIMULIA\Commands
  pause
  exit /b 1
)
set ABQ_CMD=%ABQ%
set SOIL_ONLY=SOIL_CLAMP
set SOIL_CPUS=4
call %ABQ% python iea15mw_soil_frequency.py
echo.
echo Test finished. Tell Claude the frequency in results_soil\run_log.txt
pause
