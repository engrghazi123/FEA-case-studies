@echo off
REM Case 10b (S11): the 15 Case 10 axial tubes in LS-DYNA on ONE server: 2 chains x 12 cores, about 30-60 minutes.
REM The input files runs\<job>\<job>.k are already made (on the laptop).
cd /d "%~dp0"
for %%F in (find_lsdyna.bat run_one.bat run_S11_A.bat run_S11_B.bat) do (
  if not exist "%%F" (
    echo Missing file: %%F
    pause
    exit /b 1
  )
)
for %%J in (DT080_GMNA_AX DT080_A_AX DT080_C_AX DT120_GMNA_AX DT120_A_AX DT120_C_AX DT160_GMNA_AX DT160_A_AX DT160_C_AX DT200_GMNA_AX DT200_A_AX DT200_C_AX DT240_GMNA_AX DT240_A_AX DT240_C_AX) do (
  if not exist "runs\%%J\%%J.k" (
    echo Missing runs\%%J\%%J.k
    pause
    exit /b 1
  )
)
start "S11 chain A" cmd /c run_S11_A.bat
timeout /t 10 /nobreak >NUL
start "S11 chain B" cmd /c run_S11_B.bat
echo.
echo 2 chains started (12 cores each). You can close this window.
echo When both windows say "Finished": run collect_S11_results.bat and bring back S11_results.zip.
pause
