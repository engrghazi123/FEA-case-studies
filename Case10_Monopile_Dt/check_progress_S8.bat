@echo off
REM Shows the progress of the Case 10 S8 runs. Double-click any time; it only reads files.
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0check_progress_S8.ps1"
pause
