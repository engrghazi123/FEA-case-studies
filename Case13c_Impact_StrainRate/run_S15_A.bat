@echo off
REM Case 13c (S15) chain A (12 cores): bow 11 MJ with C = 40.4 (mild steel), then bow 24.75 MJ with C = 3200. About 1.5 h.
cd /d "%~dp0"
for %%J in (IMP_BOW_11MJ_C40 IMP_BOW_25MJ_C3200) do call "%~dp0run_one.bat" %%J 12
echo.
echo Finished chain A. Log: runs\run_log_S15.txt
pause
