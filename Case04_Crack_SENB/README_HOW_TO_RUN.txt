Case 04 - Crack in a 3-point bend specimen (SENB, ASTM E399): J-integral and K_I vs the handbook formula
======================================================================================================

What to copy to the server:  the whole folder Case04_Crack_SENB (crack_senb_study.py, run_crack_study.bat)
What to run:                 double-click run_crack_study.bat   (Abaqus 2024, 1 core)
What to bring back:          ONLY the folder results_crack

The script writes the Abaqus input files itself (structured mesh refined at the crack tip) and runs
12 small 2D jobs: a mesh study at a/W = 0.5, crack lengths a/W = 0.1 ... 0.7, and one CPE8R comparison.
Each job has about 2,000-6,000 elements and takes seconds to a minute.

Results (in results_crack):
  run_log.txt        progress; one line per job with K_I from J, Abaqus K1 and the handbook value
  crack_results.csv  all results;  contours.csv  J for each of the 10 contours
  summary.txt        short table

Checked before the first run: the mesh and the input file were tested in CalculiX (no J-integral there);
a compliance check (energy release from the change of stiffness with crack length) agreed with the
handbook within 0.6-0.7 % for a/W = 0.4-0.6.
