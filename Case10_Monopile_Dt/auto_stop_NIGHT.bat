@echo off
REM Watcher for the night runs (Case 03 step 7 + Case 10), checks every 5 minutes. Log: results_dt\auto_stop_log_NIGHT.txt
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0auto_stop_NIGHT.ps1"
pause
