@echo off
REM Case 18 dropped object (S19) chain B (12 cores): DO_DT80_BOX_0p05MJ DO_DT80_BOX_0p1MJ DO_DT80_BOX_0p2MJ DO_DT80_PIPE_0p05MJ DO_DT80_PIPE_0p1MJ DO_DT80_PIPE_0p2MJ DO_DT80_PIPE_0p1MJ_L12. About 30-60 minutes.
cd /d "%~dp0"
for %%J in (DO_DT80_BOX_0p05MJ DO_DT80_BOX_0p1MJ DO_DT80_BOX_0p2MJ DO_DT80_PIPE_0p05MJ DO_DT80_PIPE_0p1MJ DO_DT80_PIPE_0p2MJ DO_DT80_PIPE_0p1MJ_L12) do call "%~dp0run_one.bat" %%J 12
echo.
echo Finished chain B. Log: runs\run_log_S19.txt
pause
