@echo off
REM L20 TEST (laptop, 1 minute): writes the middle-bay dimple input and runs an Abaqus datacheck only.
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
set RING_WRITE_ONLY=1
set RING_LOG=TEST
call %ABQ% python ring_cylinder.py
echo.
echo Finished the TEST. Log: results_ring\run_log_TEST.txt  (tell Claude)
pause
