@echo off
REM L24 FULL (laptop): rotating disc - centrifugal stresses and Campbell diagram, Abaqus S8R. 3 meshes x 8 speeds (0-10500 rpm) + free-disc stresses + one NLGEOM=NO run, about 15-30 minutes.
cd /d "%~dp0"
set ABQ="C:\SIMULIA\Commands\abq2024hf9.bat"
if not exist %ABQ% set ABQ="C:\SIMULIA\Commands\abq2024.bat"
if not exist %ABQ% (
  echo Abaqus 2024 not found in C:\SIMULIA\Commands
  pause
  exit /b 1
)
set ABQ_CMD=%ABQ%
set DISC_CPUS=4
set DISC_CHAIN=FULL
set DISC_WORK=results_L24
call %ABQ% python disc_campbell.py
echo.
echo Finished L24 FULL. Log: results_L24\run_log_FULL.txt  (tell Claude)
pause
