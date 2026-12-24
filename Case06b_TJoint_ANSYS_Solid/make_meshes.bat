@echo off
cd /d "%~dp0"
python make_tjoint_mesh.py TJ_A_open_fillet 0.6 12 0.5 open fillet 1
python make_tjoint_mesh.py TJ_B_intact_fillet 0.6 12 0.5 intact fillet 1
python make_tjoint_mesh.py TJ_C_intact_flat 0.6 12 0.5 intact flat 1
python make_tjoint_mesh.py TJ_D_intact_flat_fine 0.6 12 0.5 intact flat 1.45
python make_run_files.py
pause
