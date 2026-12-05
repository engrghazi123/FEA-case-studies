@echo off
REM Case 05 S4 gap study, part g1: gap at the inner flange edge, 1 and 2 mm, tension, normal mesh (Abaqus 2024, 2 cores)
cd /d "%~dp0"
set ABQ="C:\SIMULIA\Commands\abq2024hf9.bat"
if not exist %ABQ% set ABQ="C:\SIMULIA\Commands\abq2024.bat"
if not exist %ABQ% (
  echo Abaqus 2024 not found
  pause
  exit /b 1
)
set ABQ_CMD=%ABQ%
set FLANGE_RUNS=FL_GAP_IN_1,FL_GAP_IN_2
set FLANGE_CPUS=2
set FLANGE_PART=g1
echo Starting Case 05 gap part g1 (gap at the inner flange edge, 1 and 2 mm) ...
call %ABQ% python flange_segment.py
echo.
echo Finished gap part g1.
pause
