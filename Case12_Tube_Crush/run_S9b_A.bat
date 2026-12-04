@echo off
REM Case 12 follow-up S9b, chain A (12 cores): US4/US6 perfectly plastic again with soft contact, then US1-US5 with rounded corners (hardening steel)
cd /d "%~dp0"
for %%J in (US4_PP_S US6_PP_S US1_HD_R2 US2_HD_R2 US3_HD_R2 US4_HD_R2 US5_HD_R2) do call "%~dp0run_S9_one.bat" %%J 12
echo.
echo Finished S9b chain A. Log: runs\run_log_S9.txt
pause