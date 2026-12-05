@echo off
REM Watcher for the Case 10 follow-up runs, checks every 5 minutes. Log: results_dt_long\auto_stop_log_EXT.txt
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0auto_stop_EXT.ps1"
pause
