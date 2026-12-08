@echo off
REM Case 19 (S20) chain B (4 cores): pile in the soil with p-y springs, phi 35 / 38 / 40 deg, and phi 38 + water.
cd /d "%~dp0"
set ABQ="C:\SIMULIA\Commands\abq2024hf9.bat"
if not exist %ABQ% set ABQ="C:\SIMULIA\Commands\abq2024.bat"
if not exist %ABQ% (
  echo Abaqus 2024 not found in C:\SIMULIA\Commands
  pause
  exit /b 1
)
set ABQ_CMD=%ABQ%
set SOIL_ONLY=SOIL_PY35,SOIL_PY38,SOIL_PY40,SOIL_PY38_WATER
set SOIL_CPUS=4
set SOIL_LOG=B
call %ABQ% python iea15mw_soil_frequency.py
echo.
echo Finished chain B. Log: results_soil\run_log_B.txt
pause
