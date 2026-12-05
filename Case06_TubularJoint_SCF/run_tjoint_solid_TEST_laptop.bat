@echo off
REM Case 06 / L5: solid T-joint WITH the weld - QUICK TEST: builds and meshes joint J2 only, no analysis (a few minutes).
REM Put this file and tjoint_solid.py in the Case06_TubularJoint_SCF folder and double-click it.
REM Writes results_tjoint_solid\run_log.txt (element count) and J2_b06_g12_t05_mesh.png.
cd /d "%~dp0"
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
  echo    abaqus cae noGUI=tjoint_solid.py
  pause
  exit /b 1
)
echo Using %ABQ%
set TJS_STAGE=GEOM
set TJS_RUNS=J2_b06_g12_t05
set TJS_CPUS=4
call %ABQ% cae noGUI=tjoint_solid.py
echo.
echo Finished the test. Tell Claude (results_tjoint_solid\run_log.txt and the mesh picture).
pause
