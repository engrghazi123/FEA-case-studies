@echo off
REM Case 18 dropped object (S19) chain A (12 cores): DO_DT40_BOX_0p1MJ DO_DT40_BOX_0p25MJ DO_DT40_BOX_0p5MJ DO_DT40_PIPE_0p1MJ DO_DT40_PIPE_0p25MJ DO_DT40_PIPE_0p5MJ DO_DT40_PIPE_0p25MJ_L12. About 30-60 minutes.
cd /d "%~dp0"
for %%J in (DO_DT40_BOX_0p1MJ DO_DT40_BOX_0p25MJ DO_DT40_BOX_0p5MJ DO_DT40_PIPE_0p1MJ DO_DT40_PIPE_0p25MJ DO_DT40_PIPE_0p5MJ DO_DT40_PIPE_0p25MJ_L12) do call "%~dp0run_one.bat" %%J 12
echo.
echo Finished chain A. Log: runs\run_log_S19.txt
pause
