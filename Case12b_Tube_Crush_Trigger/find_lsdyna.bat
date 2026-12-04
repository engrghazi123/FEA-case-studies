@echo off
REM finds LS-DYNA (MPP, double precision, R16.2) and MS-MPI on this server; used by the other S9 .bat files
set DYNA=
for %%P in ("C:\bin\LS-DYNA\ls-dyna_mpp_d_R16.2_151-winx64_ifort190_avx512\ls-dyna_mpp_d_R16.2_151-g276cb33db2_winx64_ifort190_avx512_msmpi.exe" "C:\bin\LS-DYNA\ls-dyna_mpp_d_R16.2_151-g276cb33db2_winx64_ifort190_avx2_msmpi\ls-dyna_mpp_d_R16.2_151-g276cb33db2_winx64_ifort190_avx2_msmpi.exe") do (
  if not defined DYNA if exist %%P set DYNA=%%P
)
set MPIEXEC=
if defined MSMPI_BIN if exist "%MSMPI_BIN%mpiexec.exe" set MPIEXEC="%MSMPI_BIN%mpiexec.exe"
if not defined MPIEXEC if exist "C:\Program Files\Microsoft MPI\Bin\mpiexec.exe" set MPIEXEC="C:\Program Files\Microsoft MPI\Bin\mpiexec.exe"
if not defined MPIEXEC (
  where mpiexec >NUL 2>&1 && set MPIEXEC=mpiexec
)
