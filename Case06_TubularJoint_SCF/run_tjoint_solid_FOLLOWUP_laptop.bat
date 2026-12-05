@echo off
REM Case 06 / L5 follow-up (laptop, linear, 4 cores, about 30-45 min in all): joints J1 and J8 with the weld, then J2 with a 1.5x bigger weld.
REM Run the TEST file first. Put this file and tjoint_solid.py in the Case06_TubularJoint_SCF folder.
REM Results: results_tjoint_solid (tjs_summary.csv, tjs_paths.csv, run_log.txt).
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
set TJS_STAGE=RUN
set TJS_CPUS=4
echo == Joints J1 and J8 (weld radius = t) ...
set TJS_RUNS=J1_b04_g12_t05,J8_b08_g20_t07
set TJS_WELD=1.0
call %ABQ% cae noGUI=tjoint_solid.py
echo == Weld-size check: J2 with weld radius 1.5 t (results_tjoint_solid_weld1.5) ...
set TJS_RUNS=J2_b06_g12_t05
set TJS_WELD=1.5
call %ABQ% cae noGUI=tjoint_solid.py
echo.
echo Finished. Results: results_tjoint_solid\run_log.txt and results_tjoint_solid_weld1.5\run_log.txt
pause
