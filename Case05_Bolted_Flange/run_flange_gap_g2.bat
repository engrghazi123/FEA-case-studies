@echo off
REM Case 05 S4 gap study, part g2: gap at the shell side, 1 and 2 mm, tension, normal mesh (Abaqus 2024, 2 cores)
cd /d "%~dp0"
set ABQ="C:\SIMULIA\Commands\abq2024hf9.bat"
if not exist %ABQ% set ABQ="C:\SIMULIA\Commands\abq2024.bat"
if not exist %ABQ% (
  echo Abaqus 2024 not found
  pause
  exit /b 1
)
set ABQ_CMD=%ABQ%
set FLANGE_RUNS=FL_GAP_OUT_1,FL_GAP_OUT_2
set FLANGE_CPUS=2
set FLANGE_PART=g2
echo Starting Case 05 gap part g2 (gap at the shell side, 1 and 2 mm) ...
call %ABQ% python flange_segment.py
echo.
echo Finished gap part g2.
pause
