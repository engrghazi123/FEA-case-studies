@echo off
REM Case 12b (S16) chain B (12 cores): top-trigger imperfection, US3, US2, US6. About 1 h.
cd /d "%~dp0"
for %%J in (US3_HD_R2CT US2_HD_R2CT US6_HD_R2CT) do call "%~dp0run_one.bat" %%J 12
echo.
echo Finished chain B. Log: runs\run_log_S16.txt
pause
