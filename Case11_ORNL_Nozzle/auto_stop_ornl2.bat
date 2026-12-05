@echo off
REM Watcher for the Case 11 runs (time limit, checks every 5 minutes). Log: auto_stop_log_ornl2.txt
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0auto_stop_ornl2.ps1"
pause
