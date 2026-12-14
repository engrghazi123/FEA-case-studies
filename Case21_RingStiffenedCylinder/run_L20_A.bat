@echo off
REM L20 chain A (laptop, 4 cores): T 300 ring, 20 mm dimple moved to a middle bay (z 5-6 m), collapse (Riks).
REM Uses the S26 buckling result (no new LBA). About 15-30 minutes.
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
set RING_ONLY=RC_TEE_300_MID20
set RING_LOG=A
call %ABQ% python ring_cylinder.py
echo.
echo Finished chain A. Log: results_ring\run_log_A.txt  (tell Claude)
pause
