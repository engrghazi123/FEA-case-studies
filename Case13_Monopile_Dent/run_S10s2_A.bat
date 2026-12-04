@echo off
REM Case 13 STEP 2, chain A (12 cores): bow impact 11 MJ (5500 t, 2 m/s), then bow impact 24.75 MJ (5500 t, 3 m/s)
cd /d "%~dp0"
for %%J in (IMP_BOW_11MJ IMP_BOW_25MJ) do call "%~dp0run_S10_one.bat" %%J 12
echo.
echo Finished step 2 chain A. Log: runs\run_log_S10.txt
pause
