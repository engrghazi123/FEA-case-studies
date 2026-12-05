@echo off
REM Case 05 S4 GAP STUDY, QUICK TEST: coarse model (20 mm elements), 2 mm gap at the shell side, tension, a few minutes (2 cores). Run this FIRST, alone.
cd /d "%~dp0"
set ABQ="C:\SIMULIA\Commands\abq2024hf9.bat"
if not exist %ABQ% set ABQ="C:\SIMULIA\Commands\abq2024.bat"
if not exist %ABQ% (
  echo Abaqus 2024 not found
  pause
  exit /b 1
)
set ABQ_CMD=%ABQ%
set FLANGE_RUNS=FL_GAP_TEST
set FLANGE_CPUS=2
set FLANGE_PART=gaptest
echo Starting the Case 05 gap quick test ...
call %ABQ% python flange_segment.py
echo.
echo Finished the gap quick test. Send Claude results_flange\run_log_gaptest.txt and FL_GAP_TEST.msg (or tell what the window shows).
pause
