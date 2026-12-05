@echo off
REM Watcher for the Case 05 S4 gap runs (checks every 5 minutes). Log: results_flange\auto_stop_log_gap.txt
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0auto_stop_stalled_gap.ps1"
pause
