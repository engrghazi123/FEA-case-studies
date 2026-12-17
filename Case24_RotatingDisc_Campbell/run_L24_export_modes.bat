@echo off
REM L24: export mode shapes of CAMP_M (0 and 9000 rpm) for the comparison pictures, about 1 minute.
cd /d "%~dp0results_L24"
set ABQ="C:\SIMULIA\Commands\abq2024hf9.bat"
if not exist %ABQ% set ABQ="C:\SIMULIA\Commands\abq2024.bat"
call %ABQ% python ..\export_L24_modes.py
echo.
echo Finished L24 mode export: results_L24\L24_modes_F0.csv and L24_modes_F9000.csv  (tell Claude)
pause
