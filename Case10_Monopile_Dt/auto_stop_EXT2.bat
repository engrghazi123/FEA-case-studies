@echo off
REM Watcher for the Case 10 follow-up 2 runs, checks every 5 minutes. Log: results_dt_long\auto_stop_log_EXT2.txt
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0auto_stop_EXT2.ps1"
pause
