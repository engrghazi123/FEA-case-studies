@echo off
REM Watcher for the 4 coarse-mesh runs (checks every 5 minutes, stops runs stuck at their peak).
REM Log: results_mesh050\auto_stop_log.txt
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0auto_stop_stalled_mesh050.ps1"
pause
