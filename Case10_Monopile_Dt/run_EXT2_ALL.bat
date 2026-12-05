@echo off
REM Case 10 FOLLOW-UP 2 on the server (evening 2 Dec): 2 chains x 2 cores + 1 watcher.
REM   A: long tubes L = 4D (40 m): D/t 80, 120, 200, perfect / class A / class C -> results_dt_long (completes the long-tube series)
REM   B: finer mesh (elements 1.5 x smaller), D/t 160, class A and class C     -> results_dt_mesh
cd /d "%~dp0"
for %%F in (dt_cylinder.py calibrate_dent.py run_EXT2_s3.bat run_EXT2_s4.bat auto_stop_EXT2.bat auto_stop_EXT2.ps1 check_progress_EXT2.bat check_progress_EXT2.ps1) do (
  if not exist "%%F" (
    echo Missing file: %%F
    pause
    exit /b 1
  )
)
start "EXT2 s3 (long 80 A/perfect, 120 C, 200 A/perfect, mesh 160 A)" cmd /c run_EXT2_s3.bat
timeout /t 30 /nobreak >NUL
start "EXT2 s4 (long 80 C, 120 A/perfect, 200 C, mesh 160 C)" cmd /c run_EXT2_s4.bat
timeout /t 30 /nobreak >NUL
start "EXT2 watcher" cmd /c auto_stop_EXT2.bat
echo.
echo 2 chains and the watcher started. You can close this window.
echo Check the progress any time with check_progress_EXT2.bat (do not click inside the run windows).
pause
