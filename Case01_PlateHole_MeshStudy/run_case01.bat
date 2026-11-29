@echo off
REM Case 01 - plate with a hole - mesh study
REM Always runs with Abaqus 2024 HF9.
set ABQ="C:\SIMULIA\Commands\abq2024hf9.bat"
cd /d "%~dp0"
if not exist %ABQ% (
  echo Abaqus 2024 command not found: %ABQ%
  pause
  exit /b 1
)
echo Running with Abaqus 2024 HF9 ...
call %ABQ% cae noGUI=plate_hole_mesh_study.py
echo.
echo Finished. Results are in the "results" folder.
pause
