@echo off
REM Case 06 - tubular T-joint SCF: MESH CHECK on the server - 4 joints with elements half as big (2 cores, no stopper needed: linear runs)
REM Linear static analysis only - works on the laptop licence and on the server.
cd /d "%~dp0"
set ABQ=
for %%V in (abq2024hf9 abq2024 abq2025hf9 abq2025 abq2023) do (
  if not defined ABQ if exist "C:\SIMULIA\Commands\%%V.bat" set ABQ="C:\SIMULIA\Commands\%%V.bat"
)
if not defined ABQ (
  echo No Abaqus command found.
  pause
  exit /b 1
)
set TJ_RUNS=J2_b06_g12_t05,J4_b06_g20_t05,J6_b06_g12_t10,J8_b08_g20_t07
set TJ_REFINE=2
set TJ_CPUS=2
echo Using %ABQ%
call %ABQ% cae noGUI=tjoint_scf.py
echo.
echo Finished. Results are in results_tjoint_fine2 (run_log.txt, tjoint_summary.csv, tjoint_paths.csv). Tell Claude.
pause
