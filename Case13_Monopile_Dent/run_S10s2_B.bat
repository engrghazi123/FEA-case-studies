@echo off
REM Case 13 STEP 2, chain B (12 cores): sideways impact 14 MJ (7000 t, 2 m/s)
cd /d "%~dp0"
for %%J in (IMP_SIDE_14MJ) do call "%~dp0run_S10_one.bat" %%J 12
echo.
echo Finished step 2 chain B. Log: runs\run_log_S10.txt
pause
