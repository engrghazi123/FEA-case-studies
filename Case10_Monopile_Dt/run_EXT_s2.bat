@echo off
REM Case 10 follow-up chain s2 (server, 2 cores): long tubes L = 4D (DT160_C,DT240_C,DT160_GMNA), then the finer mesh (DT240_GMNA)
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

echo [s2] long tubes L = 4D: DT160_C,DT240_C,DT160_GMNA ...
set DT_L=4
set DT_MESH=1
set DT_RUNS=DT160_C,DT240_C,DT160_GMNA
set DT_PART=s2
call %ABQ% python dt_cylinder.py
echo [s2] finer mesh (1.5 x): DT240_GMNA ...
set DT_L=2
set DT_MESH=1.5
set DT_RUNS=DT240_GMNA
set DT_PART=s2
call %ABQ% python dt_cylinder.py
echo.
echo Finished follow-up chain s2. Results: results_dt_long\run_log_s2.txt and results_dt_mesh\run_log_s2.txt
pause
