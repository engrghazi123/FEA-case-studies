@echo off
REM Case 01 - Plate with a hole - automatic mesh study
REM Double-click this file, or run it from the Abaqus Command window.
cd /d "%~dp0"
call abaqus cae noGUI=plate_hole_mesh_study.py
echo.
echo Finished. Results are in the "results" folder.
pause
