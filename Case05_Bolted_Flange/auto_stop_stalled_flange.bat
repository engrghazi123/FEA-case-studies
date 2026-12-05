@echo off
REM Watcher for the Case 05 flange runs (checks every 5 minutes). Log: results_flange\auto_stop_log.txt
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0auto_stop_stalled_flange.ps1"
pause
