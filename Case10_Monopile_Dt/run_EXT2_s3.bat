@echo off
REM Case 10 follow-up 2, chain s3 (server, 2 cores): long tubes L = 4D (DT080_A,DT080_GMNA,DT120_C,DT200_A,DT200_GMNA), then the finer mesh (DT160_A)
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

echo [s3] long tubes L = 4D: DT080_A,DT080_GMNA,DT120_C,DT200_A,DT200_GMNA ...
set DT_L=4
set DT_MESH=1
set DT_RUNS=DT080_A,DT080_GMNA,DT120_C,DT200_A,DT200_GMNA
set DT_PART=s3
call %ABQ% python dt_cylinder.py
echo [s3] finer mesh (1.5 x): DT160_A ...
set DT_L=2
set DT_MESH=1.5
set DT_RUNS=DT160_A
set DT_PART=s3
call %ABQ% python dt_cylinder.py
echo.
echo Finished follow-up 2 chain s3. Results: results_dt_long\run_log_s3.txt and results_dt_mesh\run_log_s3.txt
pause
