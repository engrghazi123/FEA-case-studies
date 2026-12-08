@echo off
REM Case 19 (S20) chain A (4 cores): clamped, NREL springs, clamped + water.
cd /d "%~dp0"
set ABQ="C:\SIMULIA\Commands\abq2024hf9.bat"
if not exist %ABQ% set ABQ="C:\SIMULIA\Commands\abq2024.bat"
if not exist %ABQ% (
  echo Abaqus 2024 not found in C:\SIMULIA\Commands
  pause
  exit /b 1
)
set ABQ_CMD=%ABQ%
set SOIL_ONLY=SOIL_CLAMP,SOIL_NREL,SOIL_CLAMP_WATER
set SOIL_CPUS=4
set SOIL_LOG=A
call %ABQ% python iea15mw_soil_frequency.py
echo.
echo Finished chain A. Log: results_soil\run_log_A.txt
pause
