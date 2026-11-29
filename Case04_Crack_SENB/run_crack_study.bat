@echo off
REM Case 04 - SENB crack: J-integral and K_I vs the ASTM E399 handbook formula (Abaqus 2024, 1 core, about 5-15 min)
REM Runs with "abaqus python": no Abaqus/CAE licence needed, only the solver.
set ABQ_CMD=C:\SIMULIA\Commands\abq2024hf9.bat
cd /d "%~dp0"
if not exist "%ABQ_CMD%" (
  echo Abaqus 2024 command not found: %ABQ_CMD%
  pause
  exit /b 1
)
call "%ABQ_CMD%" python crack_senb_study.py
echo.
echo Finished. Copy ONLY the folder results_crack back to D:\Linkedin Portfolio Runs\Case04_Crack_SENB
pause
