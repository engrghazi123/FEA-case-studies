@echo off
REM Case 12 (S9) chain B (12 cores): the 6 tubes with steel WITH HARDENING (my reconstruction from the paper's Table 2)
cd /d "%~dp0"
for %%J in (US1_HD US2_HD US3_HD US4_HD US5_HD US6_HD) do call "%~dp0run_S9_one.bat" %%J 12
echo.
echo Finished S9 chain B. Log: runs\run_log_S9.txt
pause
