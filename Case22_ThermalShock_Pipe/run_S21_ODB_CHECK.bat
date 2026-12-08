@echo off
REM Case 22 (S21) - DIAGNOSTIC: lists what is inside results_shock\SHOCK_N60.odb (seconds). Copy the window text to Claude.
cd /d "%~dp0"
set ABQ="C:\SIMULIA\Commands\abq2024hf9.bat"
if not exist %ABQ% set ABQ="C:\SIMULIA\Commands\abq2024.bat"
call %ABQ% python read_shock_odb_TEST.py
pause
