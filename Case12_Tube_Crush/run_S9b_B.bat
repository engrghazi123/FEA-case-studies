@echo off
REM Case 12 follow-up S9b, chain B (12 cores): US1 with the 2.5 mm mesh again (soft contact + small mass scaling), then US6 with rounded corners
cd /d "%~dp0"
for %%J in (US1_PP_M2p5_S US6_HD_R2) do call "%~dp0run_S9_one.bat" %%J 12
echo.
echo Finished S9b chain B. Log: runs\run_log_S9.txt
pause