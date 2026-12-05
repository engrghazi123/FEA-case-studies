@echo off
REM 8-MW tower: coarse-mesh study (GMNA + GMNIA A, C, B with 67,208 elements, 2 cores, Abaqus 2024)
REM Uses results_2024\LBA_m050_LC1.odb for the dent shape if it is there; otherwise it runs that buckling analysis itself.
set ABQ="C:\SIMULIA\Commands\abq2024hf9.bat"
cd /d "%~dp0"
if not exist %ABQ% (
  echo Abaqus 2024 command not found: %ABQ%
  pause
  exit /b 1
)
if not exist "results_2024\LBA_m050_LC1.odb" (
  echo results_2024\LBA_m050_LC1.odb not found - the script will first run its own buckling analysis for the dent shape, a few minutes extra
)
call %ABQ% cae noGUI=tower_benchmark_mesh050_nonlinear.py
echo.
echo Finished. Copy ONLY the folder results_mesh050 back to the case folder on the laptop
pause
