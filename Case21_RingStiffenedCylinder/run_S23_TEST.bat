@echo off
REM Case 21 (S23) - QUICK TEST on the server: only RC_TEE_300 (4 cores). Results: results_ring\run_log_TEST.txt
cd /d "%~dp0"
set ABQ="C:\SIMULIA\Commands\abq2024hf9.bat"
if not exist %ABQ% set ABQ="C:\SIMULIA\Commands\abq2024.bat"
if not exist %ABQ% (
  echo Abaqus 2024 not found in C:\SIMULIA\Commands
  pause
  exit /b 1
)
set ABQ_CMD=%ABQ%
set RING_ONLY=RC_TEE_300
set RING_CPUS=4
set RING_LOG=TEST
call %ABQ% python ring_cylinder.py
echo.
echo Test finished. Tell Claude the result in results_ring\run_log_TEST.txt
pause
