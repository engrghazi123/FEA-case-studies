@echo off
REM Watcher for the Case 09 creep runs (checks every 5 minutes). Log: results_creep\auto_stop_log.txt
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0auto_stop_stalled_creep.ps1"
pause
