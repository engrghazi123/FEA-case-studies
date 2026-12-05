@echo off
REM Case 10 follow-up 2, chain s4 (server, 2 cores): long tubes L = 4D (DT080_C,DT120_A,DT120_GMNA,DT200_C), then the finer mesh (DT160_C)
cd /d "%~dp0"
set ABQ="C:\SIMULIA\Commands\abq2024hf9.bat"
if not exist %ABQ% set ABQ="C:\SIMULIA\Commands\abq2024.bat"
if not exist %ABQ% (
  echo Abaqus 2024 not found
  pause
  exit /b 1
)
set ABQ_CMD=%ABQ%
set DT_CPUS=2

echo [s4] long tubes L = 4D: DT080_C,DT120_A,DT120_GMNA,DT200_C ...
set DT_L=4
set DT_MESH=1
set DT_RUNS=DT080_C,DT120_A,DT120_GMNA,DT200_C
set DT_PART=s4
call %ABQ% python dt_cylinder.py
echo [s4] finer mesh (1.5 x): DT160_C ...
set DT_L=2
set DT_MESH=1.5
set DT_RUNS=DT160_C
set DT_PART=s4
call %ABQ% python dt_cylinder.py
echo.
echo Finished follow-up 2 chain s4. Results: results_dt_long\run_log_s4.txt and results_dt_mesh\run_log_s4.txt
pause
