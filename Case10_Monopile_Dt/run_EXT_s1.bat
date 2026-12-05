@echo off
REM Case 10 follow-up chain s1 (server, 2 cores): long tubes L = 4D (DT160_A,DT240_A,DT240_GMNA), then the finer mesh (DT240_A)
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

echo [s1] long tubes L = 4D: DT160_A,DT240_A,DT240_GMNA ...
set DT_L=4
set DT_MESH=1
set DT_RUNS=DT160_A,DT240_A,DT240_GMNA
set DT_PART=s1
call %ABQ% python dt_cylinder.py
echo [s1] finer mesh (1.5 x): DT240_A ...
set DT_L=2
set DT_MESH=1.5
set DT_RUNS=DT240_A
set DT_PART=s1
call %ABQ% python dt_cylinder.py
echo.
echo Finished follow-up chain s1. Results: results_dt_long\run_log_s1.txt and results_dt_mesh\run_log_s1.txt
pause
