@echo off
REM Case 10: the D/t runs that did not start in night chain s1 (part r2, 2 cores): DT120_C,DT200_C,DT160_GMNA,DT240_GMNA
cd /d "%~dp0"
set ABQ="C:\SIMULIA\Commands\abq2024hf9.bat"
if not exist %ABQ% set ABQ="C:\SIMULIA\Commands\abq2024.bat"
if not exist %ABQ% (
  echo Abaqus 2024 not found
  pause
  exit /b 1
)
set ABQ_CMD=%ABQ%
set DT_RUNS=DT120_C,DT200_C,DT160_GMNA,DT240_GMNA
set DT_CPUS=2
set DT_PART=r2
call %ABQ% python dt_cylinder.py
echo.
echo Finished D/t part r2.
pause
