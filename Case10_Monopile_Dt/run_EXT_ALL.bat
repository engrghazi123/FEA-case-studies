@echo off
REM Case 10 FOLLOW-UP on the server (night 2 Dec): 2 chains x 2 cores + 1 watcher.
REM   A: long tubes L = 4D (40 m): D/t 160 and 240, perfect / class A / class C  -> results_dt_long
REM   B: finer mesh (elements 1.5 x smaller), D/t 240, class A and perfect      -> results_dt_mesh
cd /d "%~dp0"
for %%F in (dt_cylinder.py calibrate_dent.py run_EXT_s1.bat run_EXT_s2.bat auto_stop_EXT.bat auto_stop_EXT.ps1 check_progress_EXT.bat check_progress_EXT.ps1) do (
  if not exist "%%F" (
    echo Missing file: %%F
    pause
    exit /b 1
  )
)
start "EXT s1 (long A, long 240 perfect, mesh A)" cmd /c run_EXT_s1.bat
timeout /t 30 /nobreak >NUL
start "EXT s2 (long C, long 160 perfect, mesh perfect)" cmd /c run_EXT_s2.bat
timeout /t 30 /nobreak >NUL
start "EXT watcher" cmd /c auto_stop_EXT.bat
echo.
echo 2 chains and the watcher started. You can close this window.
echo Check the progress any time with check_progress_EXT.bat (do not click inside the run windows).
pause
