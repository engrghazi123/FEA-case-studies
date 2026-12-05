@echo off
REM Case 06 - tubular T-joint SCF: MESH CHECK for out-of-plane bending (J2 and J8 with elements half as big), on the LAPTOP.
REM Linear static analysis only (works on the laptop licence). 4 cores, about 10-20 minutes.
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
set TJ_RUNS=J2_b06_g12_t05,J8_b08_g20_t07
set TJ_REFINE=2
set TJ_CPUS=4
echo Using %ABQ%
echo Out-of-plane bending ...
set TJ_LOAD=OPB
call %ABQ% cae noGUI=tjoint_scf.py
echo.
echo Finished. Results are in results_tjoint_OPB_fine2. Tell Claude.
pause
