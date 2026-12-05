@echo off
REM Case 05 L-flange segment, part p1: tension and compression on the normal mesh (Abaqus 2024, 2 cores)
cd /d "%~dp0"
set ABQ="C:\SIMULIA\Commands\abq2024hf9.bat"
if not exist %ABQ% set ABQ="C:\SIMULIA\Commands\abq2024.bat"
if not exist %ABQ% (
  echo Abaqus 2024 not found
  pause
  exit /b 1
)
set ABQ_CMD=%ABQ%
set FLANGE_RUNS=FL_TENSION,FL_COMPRESSION
set FLANGE_CPUS=2
set FLANGE_PART=p1
echo Starting Case 05 part p1 (normal mesh: tension, compression) ...
call %ABQ% python flange_segment.py
echo.
echo Finished part p1.
pause
