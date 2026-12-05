@echo off
REM Shows the progress of the night runs (Case 03 door + Case 10 D/t). Double-click any time; it only reads files.
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0check_progress_NIGHT.ps1"
pause
