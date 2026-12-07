@echo off
REM Case 10b (S11) chain A (12 cores): axial tubes in LS-DYNA, a few minutes per run.
cd /d "%~dp0"
for %%J in (DT080_GMNA_AX DT080_A_AX DT080_C_AX DT120_GMNA_AX DT120_A_AX DT120_C_AX DT160_GMNA_AX) do call "%~dp0run_one.bat" %%J 12
echo.
echo Finished chain A. Log: runs\run_log_S11.txt
pause
