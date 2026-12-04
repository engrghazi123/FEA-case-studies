@echo off
REM Case 12 follow-up S9b on LS-DYNA server 1: 2 chains x 12 cores. Double-click this file only (after the test).
REM   9 runs: US4/US6 perfectly plastic with soft contact, US1 2.5 mm mesh again, US1-US6 with rounded corners (2 t).
cd /d "%~dp0"
for %%F in (find_lsdyna.bat run_S9_one.bat run_S9b_A.bat run_S9b_B.bat) do (
  if not exist "%%F" (
    echo Missing file: %%F
    pause
    exit /b 1
  )
)
start "S9b chain A" cmd /c run_S9b_A.bat
timeout /t 10 /nobreak >NUL
start "S9b chain B" cmd /c run_S9b_B.bat
echo.
echo 2 chains started (12 cores each). You can close this window.
echo When both windows say "Finished", run collect_S9_results.bat.
pause