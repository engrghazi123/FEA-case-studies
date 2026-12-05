@echo off
REM Case 05 L-flange segment, QUICK TEST: coarse model (20 mm elements), tension only, a few minutes (Abaqus 2024, 2 cores). Run this FIRST, alone.
cd /d "%~dp0"
set ABQ="C:\SIMULIA\Commands\abq2024hf9.bat"
if not exist %ABQ% set ABQ="C:\SIMULIA\Commands\abq2024.bat"
if not exist %ABQ% (
  echo Abaqus 2024 not found
  pause
  exit /b 1
)
set ABQ_CMD=%ABQ%
set FLANGE_RUNS=FL_TEST
set FLANGE_CPUS=2
set FLANGE_PART=test
echo Starting the Case 05 quick test ...
call %ABQ% python flange_segment.py
echo.
echo Finished the quick test. Send Claude results_flange\run_log_test.txt and FL_TEST.msg (or tell what the window shows).
pause
