@echo off
REM Case 01 - plate length study only, Abaqus 2024 HF9 (5 small jobs, 1 core)
set ABQ="C:\SIMULIA\Commands\abq2024hf9.bat"
cd /d "%~dp0"
if not exist %ABQ% (
  echo Abaqus 2024 command not found: %ABQ%
  pause
  exit /b 1
)
call %ABQ% cae noGUI=plate_hole_length_study.py
echo.
echo Finished. Copy ONLY the folder "results_length" back to D:\Linkedin Portfolio Runs\Case01_PlateHole_MeshStudy
pause
