@echo off
REM Case 21 (S23) chain B (4 cores): TEE_450 and TEE_300 with ring spacing 750 mm.
cd /d "%~dp0"
set ABQ="C:\SIMULIA\Commands\abq2024hf9.bat"
if not exist %ABQ% set ABQ="C:\SIMULIA\Commands\abq2024.bat"
if not exist %ABQ% (
  echo Abaqus 2024 not found in C:\SIMULIA\Commands
  pause
  exit /b 1
)
set ABQ_CMD=%ABQ%
set RING_ONLY=RC_TEE_450,RC_TEE_300_L750
set RING_CPUS=4
set RING_LOG=B
call %ABQ% python ring_cylinder.py
echo.
echo Finished chain B. Log: results_ring\run_log_B.txt
pause
