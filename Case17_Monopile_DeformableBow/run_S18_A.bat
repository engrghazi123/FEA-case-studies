@echo off
REM Case 17 deformable bow (S18) chain A (12 cores): BOW_SOFT_11MJ BOW_STRONG_25MJ BOW_RIGID_11MJ. About 3-3.5 hours.
cd /d "%~dp0"
for %%J in (BOW_SOFT_11MJ BOW_STRONG_25MJ BOW_RIGID_11MJ) do call "%~dp0run_one.bat" %%J 12
echo.
echo Finished chain A. Log: runs\run_log_S18.txt
pause
