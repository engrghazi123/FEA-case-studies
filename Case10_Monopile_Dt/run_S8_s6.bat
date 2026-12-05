@echo off
REM Case 10 S8 chain s6 (server, 2 cores): axial compression D/t 120, 200 (perfect, A, C) + D/t 160 C; then bending re-runs of the long perfect tubes D/t 160 and 240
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
echo [s6] axial compression: DT120_A,DT120_C,DT120_GMNA,DT200_A,DT200_C,DT200_GMNA,DT160_C ...
set DT_LOAD=AXIAL
set DT_L=2
set DT_RIKS=
set DT_INC=250
set DT_RUNS=DT120_A,DT120_C,DT120_GMNA,DT200_A,DT200_C,DT200_GMNA,DT160_C
set DT_PART=s6
call %ABQ% python dt_cylinder.py
echo [s6] bending re-runs, long tube L = 4D, smaller arc length: DT160_GMNA,DT240_GMNA ...
set DT_LOAD=BEND
set DT_L=4
set DT_RIKS=0.005, 1.0, 1e-08, 0.01, 1.5
set DT_INC=600
set DT_RUNS=DT160_GMNA,DT240_GMNA
set DT_PART=s6
call %ABQ% python dt_cylinder.py
echo.
echo Finished S8 chain s6. Results: results_dt_axial\run_log_s6.txt and results_dt_long\run_log_s6.txt
pause
