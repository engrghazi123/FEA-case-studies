@echo off
REM Case 13 follow-up S10b on LS-DYNA server 2: longer tubes (8 D, and 12 D for D/t 160), plate B/D 0.5. 2 chains x 12 cores.
REM Double-click this file only. The models are the same as step 1 (which ran without problems), so no test run is needed.
cd /d "%~dp0"
for %%F in (find_lsdyna.bat run_S10_one.bat run_S10b_A.bat run_S10b_B.bat) do (
  if not exist "%%F" (
    echo Missing file: %%F
    pause
    exit /b 1
  )
)
start "S10b chain A" cmd /c run_S10b_A.bat
timeout /t 10 /nobreak >NUL
start "S10b chain B" cmd /c run_S10b_B.bat
echo.
echo 2 chains started (12 cores each). You can close this window.
echo When both windows say "Finished", run collect_S10_results.bat.
pause