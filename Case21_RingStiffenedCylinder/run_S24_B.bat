@echo off
REM Case 21 (S24) chain B (4 cores): T 300 ring with the oval imperfection, then T 300 with a 5 mm dimple (uses the LBA_TEE_300 files already in results_ring). About 35 min.
cd /d "%~dp0"
set ABQ="C:\SIMULIA\Commands\abq2024hf9.bat"
if not exist %ABQ% set ABQ="C:\SIMULIA\Commands\abq2024.bat"
if not exist %ABQ% (
  echo Abaqus 2024 not found in C:\SIMULIA\Commands
  pause
  exit /b 1
)
set ABQ_CMD=%ABQ%
set RING_ONLY=RC_TEE_300_OVAL20,RC_TEE_300_A5
set RING_CPUS=4
set RING_LOG=B
call %ABQ% python ring_cylinder.py
echo.
echo Finished chain B. Log: results_ring\run_log_B.txt
pause
