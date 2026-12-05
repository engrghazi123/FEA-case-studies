@echo off
REM Watcher for the Case 10 S8 runs, checks every 5 minutes. Log: results_dt_axial\auto_stop_log_S8.txt
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0auto_stop_S8.ps1"
pause
