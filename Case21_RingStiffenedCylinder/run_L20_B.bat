@echo off
REM L20 chain B (laptop, 4 cores): T 450 ring with the loaded end kept plane: LBA, then collapse with the 20 mm dimple.
REM About 30-60 minutes.
cd /d "%~dp0"
set ABQ="C:\SIMULIA\Commands\abq2024hf9.bat"
if not exist %ABQ% set ABQ="C:\SIMULIA\Commands\abq2024.bat"
if not exist %ABQ% (
  echo Abaqus 2024 not found in C:\SIMULIA\Commands
  pause
  exit /b 1
)
set ABQ_CMD=%ABQ%
set RING_PLANE_END=1
set RING_CPUS=4
set RING_ONLY=RC_TEE_450
set RING_LOG=B
call %ABQ% python ring_cylinder.py
echo.
echo Finished chain B. Log: results_ring\run_log_B.txt  (tell Claude)
pause
