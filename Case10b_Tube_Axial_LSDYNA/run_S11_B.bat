@echo off
REM Case 10b (S11) chain B (12 cores): axial tubes in LS-DYNA, a few minutes per run.
cd /d "%~dp0"
for %%J in (DT160_A_AX DT160_C_AX DT200_GMNA_AX DT200_A_AX DT200_C_AX DT240_GMNA_AX DT240_A_AX DT240_C_AX) do call "%~dp0run_one.bat" %%J 12
echo.
echo Finished chain B. Log: runs\run_log_S11.txt
pause
