@echo off
REM Case 13c (S15) chain B (12 cores): bow 11 MJ with C = 3200 (higher-strength steel). About 45 min.
cd /d "%~dp0"
for %%J in (IMP_BOW_11MJ_C3200) do call "%~dp0run_one.bat" %%J 12
echo.
echo Finished chain B. Log: runs\run_log_S15.txt
pause
