@echo off
REM Case 12c (S17) STEEL CURVE AFTER THE TENSILE STRENGTH on ONE LS-DYNA server: 6 runs, 2 chains x 12 cores, about 1 hour.
REM Question: does the mean crushing force come up to the tests when the steel keeps hardening at large strains?
cd /d "%~dp0"
for %%F in (find_lsdyna.bat run_one.bat run_S17_A.bat run_S17_B.bat) do (
  if not exist "%%F" (
    echo Missing file: %%F
    pause
    exit /b 1
  )
)
for %%J in (US1_HX_R2CT US2_HX_R2CT US3_HX_R2CT US4_HX_R2CT US5_HX_R2CT US6_HX_R2CT) do (
  if not exist "runs\%%J\%%J.k" (
    echo Missing runs\%%J\%%J.k
    pause
    exit /b 1
  )
)
start "S17 chain A" cmd /c run_S17_A.bat
timeout /t 10 /nobreak >NUL
start "S17 chain B" cmd /c run_S17_B.bat
echo.
echo 2 chains started (12 cores each). You can close this window.
echo When both windows say "Finished": bring back the runs folder WITHOUT the d3dump files.
pause
