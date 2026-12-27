# Case 06b – Welded tubular T-joint: hot-spot stress with a solid ANSYS model, and a correction of Case 06

**Question:** in [Case 06](../Case06_TubularJoint_SCF/) the hot-spot stress at the brace saddle came out 1.4–2.1 × the
Efthymiou equation, even with the weld in the model. Why?

**Answer: my model was wrong, not the equation.** In the Abaqus models of Case 06 the chord wall was cut open under the
brace. In a normal tubular joint the chord wall runs through and the brace is welded on top of it. With the wall intact and
the same weld, the brace saddle drops to **0.98, 1.09 and 1.42 ×** Efthymiou for the three joints (before: 1.36, 1.63, 2.10).

![Wall open against wall intact](figures/chart_wall_open_vs_intact.png)

## 1. Model

| Item | Value |
|---|---|
| Main joint (J2 of Case 06) | chord 1000 × 41.67 mm, brace 600 × 20.83 mm, 90°, chord length 8 m (β 0.6, γ 12, τ 0.5) |
| Solver | Ansys Student 2027 R1 (Mechanical APDL, batch), linear static |
| Elements | SOLID186, 20-node bricks, structured mesh; quarter model with two symmetry planes |
| Mesh source | written by my Python script (`make_tjoint_mesh.py`), not by the ANSYS mesher |
| Element length at the weld toes | t/4 = 5.2 mm, finer mesh 3.6 mm |
| Supports, load | both chord ends fixed; brace end pulled with 100 MPa |
| Steel | E = 210 GPa, ν = 0.3 |
| Hot spot | largest principal stress on the outer surface, read-out points of DNV-RP-C203 Section 4.2, as in Case 06 |

| Run | Chord wall under the brace | Weld | Nodes |
|---|---|---|---|
| A | cut open (copy of Case 06) | concave, radius t | 37,164 |
| B | intact | concave, radius t | 43,950 |
| C | intact | flat face, leg t on brace and chord | 43,950 |
| D | as C, finer mesh | flat face, leg t | 116,648 |

![Section and stress](figures/chart_section_and_stress.png)

![Mesh of the quarter model with the flat weld](figures/ansys_mesh_intact_flat_weld.png)
*The ANSYS mesh near the joint (quarter model, chord wall intact, flat weld).*

## 2. Results for J2 (hot-spot SCF)

| | Chord saddle | Chord crown | Brace saddle | Brace crown |
|---|---|---|---|---|
| Efthymiou | 6.11 | 2.49 | 6.20 | 2.53 |
| Case 06, Abaqus, wall open | 5.51 | 1.62 | 10.12 | 2.36 |
| A – ANSYS, wall open | 5.50 | 1.63 | 10.05 | 2.37 |
| B – ANSYS, wall intact | 5.38 | 2.64 | 6.77 | 1.51 |
| C – ANSYS, wall intact, flat weld | 5.00 | 2.70 | 6.42 | 1.76 |
| D – as C, finer mesh | 5.02 | 2.70 | 6.44 | 1.75 |

**The stress in ANSYS** (largest principal stress in MPa, brace pulled with 100 MPa, same colour scale 0 to 800; grey =
above 800):

| Chord wall cut open, concave weld (run A) | Chord wall intact, concave weld (run B) | Chord wall intact, flat weld (run C) |
|---|---|---|
| ![Wall open](figures/ansys_wall_open_concave_weld.png) | ![Wall intact, concave weld](figures/ansys_wall_intact_concave_weld.png) | ![Wall intact, flat weld](figures/ansys_wall_intact_flat_weld.png) |

With the wall cut open the overstressed (grey) area at the saddle is much larger. The highest value in each picture (`SMX`) is
the peak stress in the weld; the table above uses the hot-spot stress, read at the DNV distances from the weld toe.

## 3. Checks

- **Same model, other solver:** run A repeats the Abaqus result of Case 06 within 1 % at all four points.
- **Third solver:** CalculiX 2.21 on the same meshes gives the ANSYS values within 0.002.
- **Mesh:** the finer mesh changes the SCFs by at most 0.4 %.
- **Equilibrium:** support force 947,659 N, applied force 947,659 N (quarter model).
- ANSYS gives shape warnings for 744–2084 elements per run, and no shape errors.

## 4. The other two solid joints of Case 06 (CalculiX only)

Values are FE / Efthymiou, concave weld with radius t. These two joints were not run in ANSYS.

| Joint | Chord wall | Chord saddle | Chord crown | Brace saddle | Brace crown |
|---|---|---|---|---|---|
| J1 (β 0.4) | open / intact | 0.77 / 0.92 | 0.89 / 1.02 | 1.36 / 0.98 | 0.95 / 0.61 |
| J8 (β 0.8, γ 20, τ 0.7) | open / intact | 1.04 / 1.00 | 0.53 / 0.92 | 2.03 / 1.42 | 1.47 / 0.72 |

The open-wall runs repeat the Abaqus values of Case 06 within 1 % (J1) and 4 % (J8). SCF values: `results_three_joints.csv`.

## 5. What it means

1. **The hole was the main cause of the high brace saddle.** Case 06 blamed the weld size. For J2 the weld shape changes the
   brace saddle by 5 % (B to C); the hole changes it by 48 % (B to A).
2. **The low chord crown in Case 06 was also caused by the hole.** With the wall intact it is 0.92–1.06 × the equation.
3. **The brace crown now comes out below the equation** (0.60–0.72 with the concave weld, 0.70 with the flat weld on J2).
   The good match in Case 06 (0.93–0.95) was a coincidence. I have not found the reason for the low value yet.
4. **J8 is still 42 % high at the brace saddle.** Its fillet leg at the saddle is only 4.5 mm, so the weld shape may matter
   more there. This is not checked.
5. **Agreement between solvers does not prove a model.** Abaqus, ANSYS and CalculiX all give the same wrong answer for the
   joint with the hole.

**Not checked:** in-plane and out-of-plane bending, and the shell models of Case 06, which have the same hole.

## 6. Files

| File | What it is |
|---|---|
| `make_tjoint_mesh.py` | writes the mesh for ANSYS (`.cdb`) and CalculiX (needs numpy, scipy) |
| `make_run_files.py` | writes the ANSYS input files (`TJ_*.inp`), after the four meshes are made |
| `make_meshes.bat`, `run_L26.bat` | make the meshes and input files / run the four ANSYS jobs |
| `hotspot_ansys.py`, `hotspot_scf_ansys.csv` | hot-spot SCFs from the ANSYS read-out lines |
| `TJ_*_lines_ansys.csv` | stress along the four lines, from ANSYS (corner nodes only, because ANSYS stores no stress at midside nodes) |
| `results_three_joints.csv`, `make_figures.py`, `figures/` | all SCFs, charts and ANSYS pictures |
| `calculix_check/` | reader and results of the CalculiX check |

The mesh and input files (`.cdb`, `.inp`) are not stored here; `make_meshes.bat` makes them again in a few seconds.

## 7. How I worked

The scripts, the mesh and the comparison were made with an AI assistant (Claude), which also found the hole in the Case 06
model and ran the CalculiX checks. I ran the ANSYS jobs. This is a self-learning case with Ansys Student.

## References

- DNV-RP-C203 *Fatigue design of offshore steel structures*: Section 4.2 and Appendix B, Table B-1, as used in Case 06.
- P. Efthymiou (1988), *Development of SCF formulae and generalised influence functions for use in fatigue analysis*, OTJ 88.
