@echo off
REM Case 05 L-flange segment, part p2: tension and compression on the fine mesh (mesh check) (Abaqus 2024, 2 cores)
cd /d "%~dp0"
set ABQ="C:\SIMULIA\Commands\abq2024hf9.bat"
if not exist %ABQ% set ABQ="C:\SIMULIA\Commands\abq2024.bat"
if not exist %ABQ% (
  echo Abaqus 2024 not found
  pause
  exit /b 1
)
set ABQ_CMD=%ABQ%
set FLANGE_RUNS=FL_TENSION_fine,FL_COMPRESSION_fine
set FLANGE_CPUS=2
set FLANGE_PART=p2
echo Starting Case 05 part p2 (fine mesh: tension, compression) ...
call %ABQ% python flange_segment.py
echo.
echo Finished part p2.
pause
