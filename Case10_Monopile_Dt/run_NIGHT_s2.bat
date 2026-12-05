@echo off
REM NIGHT chain s2 (2 cores): first Case 03 step 7 = door with frame (class A, C) + door mesh check, then Case 10 D/t runs: DT120_A,DT200_A,DT080_C,DT160_C,DT240_C,DT120_GMNA,DT200_GMNA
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

echo [s2] Case 03 step 7: door with frame (class A, C) + door mesh check ...
pushd ..\Case03_IEA15MW_Tower
set IEA_STAGE=RUN
set IEA_RUNS=DOORFR_W_ALL_A_DIST,DOORFR_W_ALL_C_DIST,DOOR_W_ALL_A_DIST_fine
set IEA_MESH=0.75
set IEA_LOAD=DIST
set IEA_CPUS=2
set IEA_PART=s2
call %ABQ% cae noGUI=iea15mw_step7_door.py
popd
echo [s2] Case 10 D/t runs ...
set DT_RUNS=DT120_A,DT200_A,DT080_C,DT160_C,DT240_C,DT120_GMNA,DT200_GMNA
set DT_CPUS=2
set DT_PART=s2
call %ABQ% python dt_cylinder.py
echo.
echo Finished night chain s2.
pause
