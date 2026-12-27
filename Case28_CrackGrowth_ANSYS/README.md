# Case 28 – Fatigue crack growth in ANSYS: which hole does the crack find?

**Question.** A crack grows in a plate with holes. Can ANSYS predict its curved path? And how much does the start position matter?

**Answer in one line.** A shift of 3.2 mm sends the crack to a different hole. ANSYS gives the hole seen in the tests for two of three plates; in the third one the crack passes just above the small hole, but in the test it ended there.

![Crack paths](figures/1_crack_paths.png)

Video, the three cracks growing: [`figures/video_crack_growth.mp4`](figures/video_crack_growth.mp4) (13 s).

Self-learning work with Ansys Student 2027 R1.

## 1. Model

| Item | Value |
|---|---|
| Plate | 50 × 48 mm with five holes, tested by D. Wagner (2018); drawing taken from Alshoaibi (2022) [1] |
| Start crack | tip 18 mm from the left edge, 22.4, 25.6 or 23.2 mm below the top edge (plates 1, 2 and 3) |
| Load | 3.6 kN at the two holes on the left, as a smooth pressure on the hole edge, from zero to full load |
| Thickness | 4 mm (**assumed**, not given in the paper) |
| Material | steel, elastic: E = 211 GPa, ν = 0.3 |
| Crack growth law | Paris: C = 1.02e-11, m = 2.5 (units m/cycle and MPa√m **assumed**) |
| Elements | SOLID187 tetrahedra, about 44,400 nodes |
| Method | ANSYS SMART: the mesh near the crack is made new after every step of about 0.6 mm |

## 2. Where the cracks go

| Plate | Start height | Test [1] | ANSYS | Python program |
|---|---|---|---|---|
| 1 | 22.4 mm | upper large hole | upper large hole | upper large hole |
| 2 | 25.6 mm | lower large hole | lower large hole | lower large hole |
| 3 | 23.2 mm | small hole | **passes above the small hole** | **passes above the small hole** |

- Plate 3 does not agree with the test. Both programs give the same path (within 0.1 mm), so it is not an ANSYS error.
- I also tried 23.0 and 23.4 mm, a longer start crack and a smaller step in the Python program. The crack still passed.
- Plate 3 starts only 0.8 mm away from plate 1. Near such a border, small things in the test (exact start crack, pin friction, plastic zone) can decide. I did not study which one.

![Stress at the last step](figures/3_stress_last_step.png)

## 3. Stress intensity

![Stress intensity](figures/2_stress_intensity.png)

- KI grows from 23 to 76, 112 and 251 MPa√m in plates 1, 2 and 3.
- The last values are far above what most steels can carry, and the stress near the crack is above yield. A real plate would break before. The **path** is the result here, not the end of life.
- ANSYS gives 197,000, 233,000 and 238,000 cycles. These numbers depend on the assumed thickness and units, so I did not compare them with the tests.

## 4. Checks

| Check | Result |
|---|---|
| Own 2D crack program in Python (interaction integral, largest hoop stress direction) | paths within 0.3, 0.5 and 0.1 mm for plates 1, 2 and 3; KI within 5 % |
| CalculiX, same first mesh, KI from the crack opening | 640 to 700 N/mm^1.5, Python 690 |
| Stop | plates 1 and 2 stopped when the crack reached the hole; plate 3 after 45 steps, the limit I set |

The 2D program uses plane stress. For the chart its KI is divided by √(1 − ν²), because ANSYS uses plane strain inside a solid.

**Limits of this study.** Elastic material, no contact between pin and hole, no crack closure, no break criterion.

## 5. Files

| File | What it is |
|---|---|
| `make_crack_files.py` | mesh (needs gmsh, numpy) and the ANSYS input files |
| `post_crack.py`, `make_figures.py` | read the ANSYS tables, charts, picture and video (the large tables are not stored here) |
| `results_ansys/` | crack tip position, KI, KII and cycles for every step (`results_summary.csv`) and the values along the crack front |
| `own_*.json`, `python_check/` | results and code of the 2D Python program |

## 6. How I worked

The scripts, the Python check and the charts were made with an AI assistant (Claude). The ANSYS jobs ran on my computer: I started the run window, and the assistant prepared the jobs and read the results.

## References

1. A. M. Alshoaibi, Materials 15 (2022) 2937 (drawing and test results of D. Wagner, University of Texas at San Antonio, 2018): https://doi.org/10.3390/ma15082937
