@echo off
REM Case 11 (L11) - ORNL Model 2 nozzle (server): QUICK TEST of the FINE mesh only (refine 1.5), build and mesh, no analysis
cd /d "%~dp0"
set ABQ="C:\SIMULIA\Commands\abq2024hf9.bat"
if not exist %ABQ% set ABQ="C:\SIMULIA\Commands\abq2024.bat"
if not exist %ABQ% (
  echo Abaqus 2024 not found
  pause
  exit /b 1
)
if not exist ornl_model2_measured.csv (
  echo Missing file: ornl_model2_measured.csv
  pause
  exit /b 1
)
set ORNL_STAGE=GEOM
set ORNL_REFINE=1.5
set ORNL_CPUS=2
call %ABQ% cae noGUI=ornl_model2.py
echo.
echo Finished the fine-mesh test. Results: results_ornl2_fine1.5\run_log.txt and ORNL2_P_fine1p5_mesh.png
pause
