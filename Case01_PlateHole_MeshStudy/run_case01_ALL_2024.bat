@echo off
REM Case 01 - plate with a hole - FULL re-run on Abaqus 2024 HF9 (all parts, 1 core each)
REM   1. mesh study                 -> results\
REM   2. plate length + hole size   -> results_studies\
REM   3. hole size, finer mesh (v3) -> results_studies\  (final numbers)
REM   4. pictures                   -> results\
set ABQ="C:\SIMULIA\Commands\abq2024hf9.bat"
cd /d "%~dp0"
if not exist %ABQ% (
  echo Abaqus 2024 command not found: %ABQ%
  pause
  exit /b 1
)
echo [1/4] Mesh study ...
call %ABQ% cae noGUI=plate_hole_mesh_study.py
echo [2/4] Plate length and hole size studies ...
call %ABQ% cae noGUI=plate_hole_param_studies.py
echo [3/4] Hole size study, finer mesh (v3) ...
call %ABQ% cae noGUI=plate_hole_param_studies_v3.py
echo [4/4] Pictures ...
call %ABQ% cae noGUI=make_pictures.py
echo.
echo Finished. Copy ONLY the folders "results" and "results_studies" back to D:\Linkedin Portfolio Runs\Case01_PlateHole_MeshStudy\results_2024\
pause
