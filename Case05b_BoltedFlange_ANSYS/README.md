# Case 05b – Bolted L-flange with a solid bolt in ANSYS: bolt force, bolt bending and fatigue

**Question.** [Case 05](../Case05_Bolted_Flange/) modelled the bolt as a beam and used only its axial stress for fatigue.
What changes with a solid bolt that touches the flange, and how much does the bolt bending matter?

**Answer in one line.** The bolt force stays almost the same (within about 1.2 % of Abaqus for a flat flange, 1.9 % with a 2 mm gap),
but the bolt also bends. With bending included, the calculated bolt life is about **3 to 5 times shorter** for wall forces of 800 to 1200 kN.

![Bolt life with and without bending](figures/2_bolt_life_bending.png)

Self-learning work with Ansys Student 2027 R1.

## 1. Model

| Item | Value |
|---|---|
| Geometry, preload, load | as Case 05 (Madsen et al., 2017): M64 bolt, 1680 kN, flange 180 mm, wall 80 mm, 140 bolts |
| Part modelled | half of one bolt segment, both flanges, 800 mm of wall on each side |
| Bolt | solid: shank 64 mm (no thread), head, nut and washers. Head and nut are cylinders 95 mm wide (**assumed**) |
| Elements | 20-node bricks (SOLID186), 38,722 nodes with the preload section |
| Contact | flange on flange, washer on flange (CONTA174 / TARGE170), friction 0.2 |
| Preload | PRETS179 section: 1680 kN, then the bolt length is locked |
| Steel | elastic, E = 210 GPa, ν = 0.3 |

Runs: wall pulled to 1500 kN, wall pushed to −1000 kN, wall pulled with a 2 mm tapered gap (open at the wall side), and a finer mesh.

## 2. Bolt force

![Bolt force](figures/1_bolt_force.png)

| Wall force Z (kN) | ANSYS, flat | Abaqus, flat | ANSYS, 2 mm gap | Abaqus, 2 mm gap |
|---|---|---|---|---|
| −1000 | 1653.1 | 1652.1 | – | – |
| 560 | 1705.8 | 1711.4 | 1726.2 | 1739.0 |
| 1000 | 1909.2 | 1932.2 | 2013.1 | 2050.1 |
| 1500 | 2574.8 | 2592.8 | 2704.2 | 2741.1 |

- The largest difference is 1.2 % for the flat flange and 1.9 % with the gap (Z = 900 kN). ANSYS is the lower one in tension.
- The gap adds 14 % to the extra bolt force at 1500 kN (16 % in Abaqus).

**Mesh check (flat flange, 38,722 and 98,840 nodes).** The bolt force changes by less than 0.2 %:

| Z (kN) | Bolt force, normal mesh (kN) | fine mesh (kN) | Bolt moment, normal (kNm) | fine (kNm) | Stress range 0 → Z with bending, normal (MPa) | fine (MPa) |
|---|---|---|---|---|---|---|
| 560 | 1705.8 | 1705.0 | 0.154 | 0.150 | 17.1 | 16.5 |
| 944.6 | 1860.7 | 1857.6 | 0.870 | 0.861 | 111.3 | 109.8 |
| 1200 | 2144.9 | 2144.2 | 1.844 | 1.844 | 267.1 | 266.9 |
| 1500 | 2574.8 | 2572.7 | 3.123 | 3.124 | 492.7 | 492.2 |

## 3. Bolt bending

![Flange stress](figures/3_flange_stress.png)

Bending moment in the bolt (kNm), positive = more tension on the wall side:

| Wall force Z (kN) | Flat, ANSYS (mid bolt) | Flat, Abaqus (beam) | 2 mm gap, ANSYS: top / mid / bottom of the grip | 2 mm gap, Abaqus (mid) |
|---|---|---|---|---|
| 0 | 0.01 | 0.02 | 4.15 / −0.08 / −4.27 | −2.91 |
| 1000 | 1.06 | 1.14 | 5.55 / 1.36 / −2.79 | −1.35 |
| 1500 | 3.12 | 3.14 | 7.62 / 3.47 / −0.66 | 0.69 |

- **Flat flange:** the bending is the same in both programs. At 1500 kN it adds 122 MPa in the shank to the 800 MPa from the pull.
- **With the gap, the two models bend differently.** In ANSYS the bolt starts straight. When it closes the tilted flange, its two ends
  move sideways against each other, and it bends in an S shape. In Case 05 the beam followed the tilted flange from the start,
  so it had one constant bending moment. The straight bolt is the more realistic start.
- The S shape means the head and the nut see about 4 kNm from tightening alone, and the middle of the bolt almost nothing.

## 4. Fatigue with the bending included

Load cycles 0 → Z → 0. Stress range = ΔF / A<sub>s</sub> + ΔM / W<sub>s</sub>, with A<sub>s</sub> = 2676 mm² (M64), d<sub>s</sub> = 58.4 mm,
W<sub>s</sub> = π d<sub>s</sub>³/32 and ΔM at the nut side. S-N curve as in Case 05: EN 1993-1-9 detail 50 with the size factor for M64.

| Z (kN) | Flat, pull only | Flat, with bending | 2 mm gap, pull only | 2 mm gap, with bending |
|---|---|---|---|---|
| 600 | no damage | 3.6 × 10⁷ | 3.5 × 10⁷ | 2.8 × 10⁶ |
| 700 | 6.3 × 10⁷ | 4.2 × 10⁶ | 3.8 × 10⁶ | 7.0 × 10⁵ |
| 800 | 4.1 × 10⁶ | 8.1 × 10⁵ | 7.6 × 10⁵ | 1.6 × 10⁵ |
| 1000 | 2.3 × 10⁵ | 5.3 × 10⁴ | 7.3 × 10⁴ | 1.8 × 10⁴ |
| 1200 | 2.7 × 10⁴ | 7.4 × 10³ | 1.3 × 10⁴ | 3.6 × 10³ |

- Below 800 kN the effect is larger, because the stress range is close to the cut-off limit (15 times shorter for the flat flange at 700 kN).
- The wall force below which there is no damage drops from about 680 to 560 kN (flat) and from 550 to 420 kN (2 mm gap),
  read by straight lines between the load steps.
- For the flat flange, bending costs about as much life as a 2 mm gap does when only the pull is counted.
- **Case 05 used the axial stress only, so its bolt lives are too long.** Its comparison between the flanges still holds.

**Limits.** Elastic steel: from about Z = 1000 kN upwards the highest stresses in the bolt are close to or above the yield strength
of a 10.9 bolt, so the short lives are only a comparison. No thread, constant cycles, the same gap all around the ring.
Adding the bending stress to the axial stress in detail 50 is my assumption here.

## 5. Check in CalculiX

A simpler version (small mesh, washers glued to the flange, no friction between the flanges) was solved in CalculiX before the ANSYS runs.
Its bolt force is within 1.0 % of Abaqus and within 0.6 % of ANSYS at Z = −1000, 560, 944.6, 1200 and 1500 kN
(`calculix_check/calculix_bolt_force.csv`). The gap run was not checked this way.

## 6. Files

| File | What it is |
|---|---|
| `make_flange_mesh.py`, `make_run_files.py`, `make_meshes.bat` | write the meshes (`.cdb`) and ANSYS input files (`.inp`); needs numpy, scipy |
| `run_L27_TEST.bat`, `run_L27.bat` | run the small test / the four ANSYS jobs |
| `results_ansys/`, `results_abaqus/` | result tables from ANSYS; Case 05 curves used for the comparison |
| `bolt_fatigue_bending.py`, `bolt_force_compare.csv`, `bolt_fatigue_bending.csv` | comparison and bolt life |
| `make_figures.py`, `figures/` | charts and the stress picture |
| `calculix_check/` | CalculiX input writer and results |

The mesh and input files are not stored here; `make_meshes.bat` makes them again.

## 7. How I worked

The scripts, the mesh, the CalculiX check and the comparison were made with an AI assistant (Claude). I ran the ANSYS jobs.

## References

- Madsen, C. A., Kragh-Poulsen, J.-C., Thage, K. J., Andreassen, M. J. (2017), IOP Conf. Ser.: Mater. Sci. Eng. 276, 012034, https://doi.org/10.1088/1757-899X/276/1/012034 (geometry, preload).
- EN 1993-1-9:2005, Table 8.1 (detail 50, bolts in tension), as used in Case 05.
