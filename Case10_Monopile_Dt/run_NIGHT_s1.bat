@echo off
REM NIGHT chain s1 (2 cores): first Case 03 step 7 = door without frame (class A, C), then Case 10 D/t runs: DT080_A,DT160_A,DT240_A,DT120_C,DT200_C,DT080_GMNA,DT160_GMNA,DT240_GMNA
REM Needs the folders Case03_IEA15MW_Tower and Case10_Monopile_Dt side by side.
cd /d "%~dp0"
set ABQ="C:\SIMULIA\Commands\abq2024hf9.bat"
if not exist %ABQ% set ABQ="C:\SIMULIA\Commands\abq2024.bat"
if not exist %ABQ% (
  echo Abaqus 2024 not found
  pause
  exit /b 1
)
set ABQ_CMD=%ABQ%

echo [s1] Case 03 step 7: door without frame (class A, C) ...
pushd ..\Case03_IEA15MW_Tower
set IEA_STAGE=RUN
set IEA_RUNS=DOOR_W_ALL_A_DIST,DOOR_W_ALL_C_DIST
set IEA_MESH=0.75
set IEA_LOAD=DIST
set IEA_CPUS=2
set IEA_PART=s1
call %ABQ% cae noGUI=iea15mw_step7_door.py
popd
echo [s1] Case 10 D/t runs ...
set DT_RUNS=DT080_A,DT160_A,DT240_A,DT120_C,DT200_C,DT080_GMNA,DT160_GMNA,DT240_GMNA
set DT_CPUS=2
set DT_PART=s1
call %ABQ% python dt_cylinder.py
echo.
echo Finished night chain s1.
pause
