@echo off
REM Case 12 follow-up S9c, chain A (12 cores): rounded corners (2 t) + stronger corner zone (EN 1993-1-3), US3, US2, US5
cd /d "%~dp0"
for %%J in (US3_HD_R2C US2_HD_R2C US5_HD_R2C) do call "%~dp0run_S9_one.bat" %%J 12
echo.
echo Finished S9c chain A. Log: runs\run_log_S9.txt
pause
