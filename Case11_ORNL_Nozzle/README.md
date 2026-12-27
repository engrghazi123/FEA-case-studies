# Case 11 – Pressure vessel nozzle: shell FE model validated against 456 strain gauges (ORNL test)

**Why this case.** Nozzle-to-shell junctions are where pressure vessels and piping have their highest stresses, and
the finite-element models used for them today are rarely checked against real measurements. Oak Ridge National
Laboratory (ORNL) built a carefully machined steel test model in the 1970s, glued 152 three-gauge rosettes on it
(456 strain gauges), and published every reading. For internal pressure, 149 rosettes have readings (Table A.1). The report is a US government report. Fifty years later it is still one of the
cleanest data sets for this question: **does my model give the stresses that were actually measured?**

**Short answer.**

- Along the gauge lines the model and the test agree reasonably well (mean difference 0.23–0.48 × the nominal stress
  per line), best away from the junction.
- At the junction the model is **too low**: at the highest gauge the test gives **9.0 ×** nominal, my model **6.6 ×**
  (27 % lower).
- ORNL's own 1975 shell finite-element model gives almost the same values as mine (about 6.2 × at that gauge, and
  7.7 × as its highest value anywhere), and the report rates its pressure agreement as "excellent". So both shell
  models, 50 years apart, miss the measured peak by about the same amount.

![chart](figures/chart_ornl2_crotch.png)

| Shell model, internal pressure 60 psi | Close-up of the junction |
|---|---|
| ![Whole model](figures/pic_C11_whole_mises.png) | ![Junction](figures/pic_C11_junction_mises.png) |

*Von Mises stress in psi (colour scale 0–12 000 psi, largest value through the wall), half model shown mirrored. Away
from the junction the stress is about 3000 psi, as the hand value $p R_m / t$ = 2970 psi. The highest value
(26 464 psi, about 8.9 × nominal, at the crotch) sits on the line where the two shell mid-surfaces meet; a shell model
has no weld or fillet there, so this peak depends on the mesh. The comparison with the strain gauges, a little away from
that line, is the result of this case.*

Video, a walk over the junction with the test gauges: [`figures/video_junction_walk.mp4`](figures/video_junction_walk.mp4) (17 s).

## 1. The test (ORNL-5021, Model 2)

| Item | Value (inches, as in the report) |
|---|---|
| Cylinder and nozzle | outside diameter 10.0, wall 0.10 (d/D = 1, D/t = 100), no fillets, no reinforcement, machined |
| Lengths | cylinder 39 (19.5 each side of the nozzle axis); nozzle 19.5 from the cylinder axis |
| Ends | one cylinder end built in; the other cylinder end and the nozzle end clamped in heavy fixtures that "constrained the end circles of the shell to remain plane circles" (report, Sect. 2.4) |
| Material | carbon steel, E = 30 × 10⁶ psi, ν = 0.3 |
| Load (this case) | internal pressure 60 psi (closed ends) |
| Nominal stress | $\sigma_{nom} = p R_m / t = 60 \times 4.95 / 0.1 = 2970$ psi |
| Gauges | 152 delta rosettes (149 with pressure readings) on the outer and inner surface, along the 0° (longitudinal) and 270° (transverse) planes and round the junction ("crotch"), Table A.1 |

I typed the 149 rosettes from the scanned Table A.1 by hand (`ornl_model2_measured.csv`). Every row was checked by
computing the stresses again from its three strains; all agree with the printed stresses within 2 %.
Three strain readings were unreadable in the scan and were taken back from the printed stresses (noted in the file).

## 2. The Abaqus model

| Item | Choice |
|---|---|
| Geometry | the two **mid-surfaces** (radius $R_m$ = 4.95 in.), joined along their intersection line; half model (plane of symmetry z = 0) |
| Elements | S4R shells (a few S3R), 5 integration points through the wall |
| Mesh | 0.025 in. (t/4) in a 1.2 in. band round the junction and on the gauge lines, 0.06 in. up to 7.5 in. from the nozzle axis, 0.30 in. far away: **304 000 elements**; check mesh 1.5 × finer: **701 000 elements** |
| Supports | built-in end clamped; the free cylinder end and the nozzle end tied to rigid end plates (kinematic coupling) |
| Loads | 60 psi on the inside; end thrust $p \pi r_i^2$ on both end plates (closed ends) |
| Read-out | stresses on the outer and inner face (top and bottom integration point of the shell), at each rosette position measured from the mid-surface intersection, as in the report; along and across each gauge line |

Linear elastic, one load step; 5 minutes on a laptop (4 cores) for the normal mesh.

## 3. Checks before comparing with the test

1. **Equilibrium.** Round the cut at x = −12 in., the axial force in the wall adds up to **2263 lbf**, equal to the end
   thrust on the half model ($p \pi r_i^2 / 2$ = 2263 lbf), difference 0.0 %. The hoop membrane stress there is
   2970–2974 psi, equal to $p R_m / t$ = 2970 psi.
2. **The axial stress is not uniform there**, even 7 in. from the nozzle: 3057 psi on top, −63 psi at the side,
   2245 psi at the bottom (the mean is the expected $p r_i^2/(2 R_m t)$ = 1455 psi). The cylinder is short (3.9 D)
   and the hole is as wide as the cylinder. The measured gauges on the top line show the same high axial stress.
3. **Mesh.** The 1.5 × finer mesh changes the mean difference from the test by less than 0.003 × nominal and the stress at
   the highest gauge by 0.2 % (6.55 → 6.57 × nominal).

## 4. Results

Difference between model and test, for the two principal stresses of each rosette, divided by the nominal stress
(fine mesh; `results_ornl2_shell_fine1p5/ornl2_summary.csv`):

| Gauge group | Rosettes | Mean difference | Largest difference |
|---|---|---|---|
| 0° line, cylinder | 22 | 0.38 × | 1.76 × |
| 0° line, nozzle | 21 | 0.38 × | 2.13 × |
| 180° line, cylinder | 2 | 0.23 × | 0.34 × |
| 270° line, cylinder | 23 | 0.30 × | 0.75 × |
| 270° line, nozzle | 24 | 0.48 × | 1.53 × |
| round the junction, cylinder | 27 | 0.65 × | 1.96 × |
| round the junction, nozzle | 28 | 0.59 × | 3.00 × |
| **all** | **147** | **0.47 ×** | **3.00 ×** |

Two rosettes on the inside surface sit exactly on the junction line (position "*" in the report). A shell model has
no meaningful value on its intersection line, so they are left out of the table and the charts.

**Highest gauge:** outside of the nozzle, 180° (towards the built-in end), 1/8 in. from the junction:
test 26 788 psi = **9.02 ×** nominal, model 19 500 psi = **6.57 ×** (27 % lower).
**Highest model value anywhere** (element centres, outer face): 23 668 psi = **7.97 ×** nominal, on the outside of the
cylinder at about 0–2°, right at the junction (normal mesh: 7.92 ×, same place).

![lines](figures/chart_ornl2_lines.png)

![parity](figures/chart_ornl2_parity.png)

## 5. Comparison with ORNL's own 1975 analysis

The report also compares the gauges with a shell finite-element model of 1975 (HCT triangles, 993 nodes,
Sect. 3.3). Its results are given as curves in Figs. 10–12 (printed pages 23–25) and as one table value:

| | Test | ORNL 1975 shell model | My shell model (2026) |
|---|---|---|---|
| Highest stress (report Sect. 4.1 and Table 2) | 9.0 × (outside nozzle, 180°) | 7.7 × (outside cylinder, 0°) | 7.97 × (outside cylinder, about 0–2°) |
| Outside nozzle, 180°, 1/8 in. | 9.0 × | about 6.2 × (read from Fig. 12) | 6.6 × |
| 270° line, bottom of the cylinder, outer / inner face, along the line | 0.7 / 1.4 × | about 0.9 / 1.1 × (read from Fig. 11) | 1.06 / 0.93 × |

Values marked "about" were read by eye from the scanned figures (± about 0.3 × nominal).
The report itself notes that "the stresses at the inside surface are somewhat underestimated by the finite-element
predictions" (0° line), and rates the overall pressure agreement as "excellent" (Table 2).

So my model reproduces the 1975 model, including where it differs from the test. Possible reasons for the common gap
(not proven here):

- **A shell is weakest exactly here.** The two walls are joined along a line at their mid-surfaces; the real corner
  has material and a finite size. The gauges at 1/8 in. are only 1.25 wall thicknesses from that line.
- **Steep gradients.** Near the junction the stress falls by about 1.5 × nominal per 1/8 in. (0° line, outside);
  a gauge that is
  a few hundredths of an inch closer to the junction, or a gauge length that averages over the gradient, changes the
  reading noticeably.
- **The real test piece.** Wall thickness and roundness of a machined model are never perfect; the test is not exactly
  symmetric (9.0 × at 180° but 7.9 × at 0°, where the model gives the same value at both).

A model with **solid elements in a small band round the junction** (shells elsewhere) would test the first reason.
That would be a natural next check.

## 6. What did not work first (kept, because it is part of the honest story)

1. **Tetrahedral solid model** (`ornl_model2.py`): quadratic tetrahedra in a 0.1 in. wall needed **7.2 million
   elements** for the normal mesh (server test, 2 Dec 2026), far too many to solve. Thin walls and free tetrahedral
   meshes do not go together.
2. **First shell mesh:** the finest size was applied to whole gauge lines instead of only near the junction:
   979 000 elements. Fixed with the 1.2 in. junction band (304 000).
3. **First "far-field" check:** I compared one point at x = −12 in. with the textbook axial stress (1455 psi) and got
   3043 psi. The model was right; the check was wrong (see Sect. 3, point 2). Replaced by the equilibrium check.

## 7. Honest limits

- Shell model only; the junction itself is idealised (see Sect. 5).
- Linear elastic; one load case (pressure) of the 16 in the report.
- The test geometry is taken as nominal (no measured thicknesses).
- Comparison values from the 1975 model are partly read from scanned figures.

## 8. Files

| File | What it does |
|---|---|
| `ornl_model2_measured.csv` | the 149 rosettes (ORNL-5021, Table A.1), with the checks described in Sect. 1 |
| `ornl_model2_shell.py` | builds the shell model in Abaqus/CAE (no GUI), runs it, reads the stresses at the rosettes; stages GEOM / RUN / POST |
| `run_ornl2_shell_TEST_laptop.bat`, `run_ornl2_shell_laptop.bat`, `run_ornl2_shell_POST_laptop.bat` | mesh test, full run (normal + fine mesh), read-out again |
| `make_ornl2_charts.py` | the three charts and `ornl2_summary.csv` |
| `results_ornl2_shell*/` | `run_log.txt`, `ornl2_compare.csv` (every rosette: test and model), `fe_lines.csv`, pictures |
| `ornl_model2.py` | the first (tetrahedral solid) attempt, kept for reference |

## 9. Sources

- R.C. Gwaltney, S.E. Bolt, J.W. Bryson (1975), *Theoretical and Experimental Stress Analyses of ORNL Thin-Shell
  Cylinder-to-Cylinder Model 2*, ORNL-5021, Oak Ridge National Laboratory (US government report, available from OSTI).
  Test description Sect. 2; finite-element model Sect. 3; pressure results Sect. 4.1, Figs. 10–12, Table 2;
  measured stresses Table A.1.

## 10. How AI was used

Claude (Anthropic) wrote the Python scripts (model, read-out, checks, charts), helped transcribe and check the gauge
table, read the comparison values from the report, and wrote the first draft of this text. I chose the case, ran
Abaqus, checked the logs, the pictures and every number, and decided what to publish.
