@echo off
REM L24 TEST (laptop): rotating disc - centrifugal stresses and Campbell diagram, Abaqus S8R. Free disc at 6000 rpm + clamped disc frequencies at 0 / 4500 / 9000 rpm, about 3-5 minutes.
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
set DISC_CHAIN=TEST
set DISC_WORK=results_L24
call %ABQ% python disc_campbell.py
echo.
echo Finished L24 TEST. Log: results_L24\run_log_TEST.txt  (tell Claude)
pause
