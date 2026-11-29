@echo off
REM Case 04 follow-up: why is K_I about 0.7 %% below the handbook? 8 small jobs (Abaqus 2024, 1 core, a few minutes)
REM Needs crack_senb_study.py in the same folder.
set ABQ_CMD=C:\SIMULIA\Commands\abq2024hf9.bat
cd /d "%~dp0"
if not exist "%ABQ_CMD%" (
  echo Abaqus 2024 command not found: %ABQ_CMD%
  pause
  exit /b 1
)
call "%ABQ_CMD%" python crack_senb_followup.py
echo.
echo Finished. Copy ONLY the folder results_crack_followup back to D:\Linkedin Portfolio Runs\Case04_Crack_SENB
pause
