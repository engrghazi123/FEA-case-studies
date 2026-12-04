@echo off
REM Case 12b (S16) chain A (12 cores): top-trigger imperfection, US4, US1, US5. About 1 h.
cd /d "%~dp0"
for %%J in (US4_HD_R2CT US1_HD_R2CT US5_HD_R2CT) do call "%~dp0run_one.bat" %%J 12
echo.
echo Finished chain A. Log: runs\run_log_S16.txt
pause
