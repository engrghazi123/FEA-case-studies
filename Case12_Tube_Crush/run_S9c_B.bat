@echo off
REM Case 12 follow-up S9c, chain B (12 cores): rounded corners (2 t) + stronger corner zone (EN 1993-1-3), US4, US6, US1
cd /d "%~dp0"
for %%J in (US4_HD_R2C US6_HD_R2C US1_HD_R2C) do call "%~dp0run_S9_one.bat" %%J 12
echo.
echo Finished S9c chain B. Log: runs\run_log_S9.txt
pause
