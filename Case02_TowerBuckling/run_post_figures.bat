@echo off
REM 8-MW tower: clean pictures + load-deflection curves from the existing result files (Abaqus 2024, no solver run)
set ABQ="C:\SIMULIA\Commands\abq2024hf9.bat"
cd /d "%~dp0"
if not exist %ABQ% (
  echo Abaqus 2024 command not found: %ABQ%
  pause
  exit /b 1
)
call %ABQ% cae noGUI=make_post_figures.py
echo.
echo Finished. Copy ONLY the folder "post_figures" back to D:\Linkedin Portfolio Runs\Case02_TowerBuckling
pause
