@echo off
REM Case 17 deformable bow (S18) chain B (12 cores): BOW_STRONG_11MJ BOW_SOFT_25MJ. About 3-3.5 hours.
cd /d "%~dp0"
for %%J in (BOW_STRONG_11MJ BOW_SOFT_25MJ) do call "%~dp0run_one.bat" %%J 12
echo.
echo Finished chain B. Log: runs\run_log_S18.txt
pause
