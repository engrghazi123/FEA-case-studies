@echo off
REM Case 07: pictures of buckling shapes from results_cyl - no solver run, 1 core, a few minutes.
REM Put this file and make_cyl_pictures.py in the Case07_Cylinder_LBA folder and double-click it.
REM Needs the .odb files in results_cyl.
cd /d "%~dp0"
set ABQ=
for %%V in (abq2024hf9 abq2025hf9 abq2024 abq2025 abq2023 abq2022) do (
  if not defined ABQ if exist "C:\SIMULIA\Commands\%%V.bat" set ABQ="C:\SIMULIA\Commands\%%V.bat"
)
if not defined ABQ (
  where abaqus >NUL 2>NUL && set ABQ=abaqus
)
if not defined ABQ (
  echo No Abaqus command found. Open the Abaqus Command window in this folder and type:
  echo    abaqus cae noGUI=make_cyl_pictures.py
  pause
  exit /b 1
)
echo Using %ABQ%
call %ABQ% cae noGUI=make_cyl_pictures.py
echo.
echo Finished. The pictures are in figures_raw. Tell Claude.
pause
