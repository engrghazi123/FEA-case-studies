@echo off
REM Case 10: the D/t runs that did not start in night chain s1 (part r1, 2 cores): DT080_A,DT160_A,DT240_A,DT080_GMNA
cd /d "%~dp0"
set ABQ="C:\SIMULIA\Commands\abq2024hf9.bat"
if not exist %ABQ% set ABQ="C:\SIMULIA\Commands\abq2024.bat"
if not exist %ABQ% (
  echo Abaqus 2024 not found
  pause
  exit /b 1
)
set ABQ_CMD=%ABQ%
set DT_RUNS=DT080_A,DT160_A,DT240_A,DT080_GMNA
set DT_CPUS=2
set DT_PART=r1
call %ABQ% python dt_cylinder.py
echo.
echo Finished D/t part r1.
pause
