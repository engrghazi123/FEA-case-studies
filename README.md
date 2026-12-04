# FEA case studies – AI-assisted finite element analysis

Short, fully scripted finite element (FE) case studies in **Abaqus/Standard** (implicit) and **LS-DYNA** (explicit),
written with Python. Every case follows the same steps:

1. **Problem** – the part, the load and the design rule or reference solution.
2. **Model** – a short description of the FE model.
3. **Check** – comparison with a hand calculation, a textbook formula, a design standard, a published benchmark or published tests, plus a mesh study.
4. **Design study** – a script runs many design variants automatically (where relevant).
5. **Result and decision** – charts and a clear conclusion, including what did **not** match.
6. **What AI did / what I checked** – an honest note on how AI tools (Claude) were used and what I verified myself.

## Cases

### Abaqus/Standard

| # | Case | What is checked | Result |
|---|------|-----------------|--------|
| 01 | [Plate with a central hole](Case01_PlateHole_MeshStudy/) | Stress concentration factor vs. Peterson / Heywood, mesh study, equilibrium check | Converged K<sub>t</sub> = 2.52, within 0.6 % of the textbook values |
| 02 | [Buckling of an 8 MW wind turbine tower](Case02_TowerBuckling/) | All 11 analyses of a published benchmark (LBA, MNA, GMNA, GMNIA with dents to EN 1993-1-6) | Every load factor within 0.35 % of the published values |
| 03 | [Shell buckling of the IEA 15 MW reference tower](Case03_IEA15MW_Tower/) | GMNIA to EN 1993-1-6 with code dents, load spread, dents at the welds, door opening; natural frequency vs. the NREL report | Passes by 0.07 % without a dent; class A dent −10 %, class C −28 %; spreading the wind load +23 %; bare door −3.2 %; f<sub>1</sub> 0.179 Hz (NREL 0.170 Hz) |
| 04 | [Crack in a 3-point bend specimen](Case04_Crack_SENB/) | J-integral K<sub>I</sub> vs. the ASTM E399 formula and Bakker (1995) | Within 0.07 % of Bakker; explains a 2.7 % gap to the ASTM formula |
| 14 | [Surface crack in a plate](Case14_SurfaceCrack/) | K along the crack front (3D contour integrals) vs. Newman–Raju (1981), tension and bending, 9 crack shapes, 3 meshes | Tension within ±5 % for 6 of 9 cracks (Newman–Raju conservative at the deepest point); bending of long, deep cracks up to 16 % higher (open point) |
| 15 | [Burst pressure of a corroded pipe](Case15_CorrodedPipe/) | Elastic-plastic burst (Riks) of an X65 pipe with a corrosion patch vs. DNV-RP-F101; hand check; mesh check | FE 12–16 % above DNV for most patches (25 % for the deepest): DNV is on the safe side; plain pipe within 0.7 % of theory |
| 16 | [Stress around a hole in a composite laminate](Case16_OpenHole/) | Hoop stress along the hole edge vs. the Lekhnitskii solution for 5 carbon/epoxy ply stacks (laminate theory), real ply stack check, mesh and width check | K<sub>t</sub> from 2.4 to 6.8 depending on the ply stack; Abaqus within 0.5 % of Lekhnitskii for every laminate, including the 55° peak of the ±45° laminate |

### LS-DYNA

| # | Case | What is checked | Result |
|---|------|-----------------|--------|
| 12 | [Axial crushing of square steel tubes](Case12_Tube_Crush/) | Peak and mean crushing force vs. 6 published tests (Park, Cho & Kim 2022); corner rounding and cold-formed corner strength | Mean force 6–17 % below the tests with the realistic model; the simple model matched better partly because errors cancel |
| 12b | [Tube crushing with a top trigger](Case12b_Tube_Crush_Trigger/) | Where the folds start, compared with the test photos | Folds now start at the top as in the tests, peak force within 4 %; mean force still 6–21 % low |
| 13 | [Ship impact on a 10 m monopile](Case13_Monopile_Dent/) | Dent depth vs. the DNV-RP-C204 denting curve; tube length; the real IEA 15 MW monopile | Short tube within about 15 % of DNV; a long free tube dents up to 2 times deeper; real monopile −8 % to +7 % for 11–25 MJ |
| 13c | [Ship impact: strain-rate effect](Case13c_Impact_StrainRate/) | Same impact with Cowper–Symonds strain-rate hardening | Dent only 2–4 % smaller: the results without it are slightly on the safe side |

Coming next: tube crushing with a steel curve that keeps hardening after the tensile strength (12c) and a mesh check of
the monopile dent (13b).

## How the cases are run

Each case is one self-contained folder with the Python scripts, start files (`.bat`) and a README that explains how to run it.
Most scripts run without the Abaqus GUI, for example:

```
abaqus cae noGUI=<script>.py
abaqus python <script>.py
```

For the LS-DYNA cases a Python script writes the keyword file (`.k`), and a `.bat` file runs LS-DYNA R16 (MPP, double
precision). The results are read from the `binout` files with Python (`lasso-python`), and the pictures are drawn
from the `d3plot` files with Python as well.

Results (CSV tables, summaries, charts and pictures) are stored in each case folder. Large Abaqus and LS-DYNA files (`.odb`, `.cae`, `.k`, `d3plot`, `binout`, …) are not stored in this repository.

## Notes

- Abaqus and LS-DYNA were used under university licences for educational, non-commercial work.
- All figures and results in this repository are my own. Textbook and paper sources are cited in each case; copyrighted papers are not stored here.

Author: Amer Riaz Ghazi – mechanical engineer, PhD researcher in nonlinear finite element simulation. [LinkedIn](https://www.linkedin.com/in/amer-riaz-ghazi-311440108)
