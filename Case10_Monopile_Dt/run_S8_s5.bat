@echo off
REM Case 10 S8 chain s5 (server, 2 cores): axial compression D/t 80, 240 (perfect, A, C) + D/t 160 A and perfect; then bending re-run of the long perfect tube D/t 120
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
set DT_MESH=1
echo [s5] axial compression: DT080_A,DT080_C,DT080_GMNA,DT240_A,DT240_C,DT240_GMNA,DT160_A,DT160_GMNA ...
set DT_LOAD=AXIAL
set DT_L=2
set DT_RIKS=
set DT_INC=250
set DT_RUNS=DT080_A,DT080_C,DT080_GMNA,DT240_A,DT240_C,DT240_GMNA,DT160_A,DT160_GMNA
set DT_PART=s5
call %ABQ% python dt_cylinder.py
echo [s5] bending re-runs, long tube L = 4D, smaller arc length: DT120_GMNA ...
set DT_LOAD=BEND
set DT_L=4
set DT_RIKS=0.005, 1.0, 1e-08, 0.01, 1.5
set DT_INC=600
set DT_RUNS=DT120_GMNA
set DT_PART=s5
call %ABQ% python dt_cylinder.py
echo.
echo Finished S8 chain s5. Results: results_dt_axial\run_log_s5.txt and results_dt_long\run_log_s5.txt
pause
