@echo off
REM Case 21 (S24) chain A (4 cores): flat-bar ring with an oval imperfection of 20 mm. About 25 min.
cd /d "%~dp0"
set ABQ="C:\SIMULIA\Commands\abq2024hf9.bat"
if not exist %ABQ% set ABQ="C:\SIMULIA\Commands\abq2024.bat"
if not exist %ABQ% (
  echo Abaqus 2024 not found in C:\SIMULIA\Commands
  pause
  exit /b 1
)
set ABQ_CMD=%ABQ%
set RING_ONLY=RC_FLAT_180x20_OVAL20
set RING_CPUS=4
set RING_LOG=A
call %ABQ% python ring_cylinder.py
echo.
echo Finished chain A. Log: results_ring\run_log_A.txt
pause
