# Case 02 – 8 MW wind turbine tower: shell buckling benchmark to EN 1993-1-6 (LBA to GMNIA)

**In one sentence:** I rebuilt the published 8-MW tower shell-buckling benchmark in Abaqus with Python scripts,
ran all 11 analyses of the reference solution (linear, plastic, nonlinear, nonlinear with dents),
and every load factor agrees with the published value within **0.35 %**.

![11 analyses, all within 0.35 %](figures/chart_scorecard.png)

---

## 1. Why this problem

Large wind turbine towers are thin steel tubes: about 5.5 m wide with walls of only 13–17 mm.
Under wind they bend, one side is pressed together, and a thin tube under pressure can suddenly **buckle** –
the wall folds inward like a squeezed drink can.

The European standard for steel shells (EN 1993-1-6, new version prEN 1993-1-6) allows the designer to check
this with a full nonlinear finite element analysis that includes steel yielding, large deformations and a small
built-in dent ("imperfection"). This is called **GMNIA**. It is powerful, but easy to get wrong:
the dent shape and size, the mesh and the solver settings all change the answer.

To test how well engineers do this, an international **"round-robin" exercise** was run in 2022: 29 teams from industry and universities analysed the same tower segment
(Sadowski et al. 2023, Part 1). Their results scattered widely. A detailed **reference solution** was then
published by A.J. Sadowski (Imperial College London) and M. Seidel (Siemens Gamesa) (Part 2), and it is meant for exactly this use: to check your own model.

**My goal:** reproduce that reference solution, step by step, before I use the same method on a new tower
(Case 03, the IEA 15 MW reference turbine).

## 2. The structure and the loads

The upper 36 m of an 8-MW steel tower (Table 1 of the paper):

| Item | Value |
|---|---|
| Length modelled | 35.26 m of shell + 0.6 m top flange |
| Radius | 2.07 m (top) to 2.75 m (bottom) |
| Wall | 14 welded rings ("strakes"), 13–17 mm thick; 10 conical, 4 cylindrical |
| Steel | $E = 210$ GPa, $\nu = 0.3$, $f_y = 345$ MPa, ideal elastic–plastic, $\rho = 7850$ kg/m³ |
| Base | fully fixed |

Loads at the top (design values), plus self-weight. In every analysis **all loads are scaled together** by one
**load factor** (LPF): LPF = 1.0 means exactly the design load.

| Load case | Horizontal force $Q$ | Bending moment $M$ | Vertical force $V$ | Twisting moment $T$ |
|---|---|---|---|---|
| LC1 | 1.76 MN | 33 MNm | 4 MN | – |
| LC2 | 1.60 MN | 30 MNm | 4 MN | 22 MNm |

## 3. The model (Abaqus/Standard 2024, fully scripted in Python)

- **Shell of revolution**, 266,513 **S4R** shell elements – the same mesh as the paper
  (247 elements around the tower, 58–89 along each strake). A coarser mesh with half the elements in each direction (67,208, four times fewer) is used as a check (Section 4.3).
- **Top flange** as one pipe beam element (B31), tied to the top edge of the shell.
- **Base** tied to one fully fixed point (kinematic coupling).
- Strake joints where the radius does not change (the 4 cylinders at the bottom) are cut with a datum plane,
  so that every strake gets its own thickness.

The analyses follow the order of the standard:

| Name | What it does (simple words) |
|---|---|
| **LA** | linear: small deformations, no yielding → reactions and top deflection (sanity check) |
| **LBA** | linear buckling: load factor at which the *perfect, elastic* shell would first buckle |
| **MNA** | plastic collapse: the steel yields through, no buckling (small deformations) |
| **GMNA** | large deformations + yielding, perfect shell |
| **GMNIA** | the same as GMNA, but with a small dent built into the shell |

**The dent (imperfection).** The shape is the first buckling mode from the LBA (largest buckle at 8.14 m
above the base, in Strake 112, on the compressed side). Its size follows the three fabrication quality classes
of prEN 1993-1-6 (A = best, C = worst allowed):

$$\text{SF} = \delta_0 \cdot c_\delta, \qquad \delta_0 = 4.87 / 8.12 / 13.0\ \text{mm (class A / B / C)}$$

with the calibration factor $c_\delta = 0.57$ for an outward dent (+) and $0.54$ for an inward dent (−),
taken from Section 8 of the paper
(the factor $c_{SF}$ is 1 because the buckling mode is scaled to a largest radial displacement of 1). This gives a dent depth of **2.78 / 4.63 / 7.41 mm** (paper: 2.79 / 4.65 / 7.44 mm).
The dent is written directly into the node coordinates of the input file.

**Solver.** MNA, GMNA and GMNIA use the arc-length (Riks) method, so the analysis can follow the load path
past its peak. The load factor is read from the base reaction: $\text{LPF} = -RF_1 / Q$.
MNA: geometric nonlinearity off, value at the last of 100 increments (as in the paper).
GMNA/GMNIA: geometric nonlinearity on, the result is the highest load factor reached
(for GMNA the paper uses the bifurcation criterion C2 of prEN 1993-1-6; both give the same value here).

![Where the tower buckles: whole tower, buckling shape, collapse](figures/tower_buckle_and_collapse.png)

## 4. Results

### 4.1 Linear analysis and linear buckling (paper mesh)

| Quantity | LC1 ours | LC1 paper | LC2 ours | LC2 paper |
|---|---:|---:|---:|---:|
| Top deflection $U_1$ (mm) | 266.6 | 267 | 242.4 | 242 |
| Base moment $RM_3$ (Nmm) | 9.611e10 | 9.61e10 | 8.737e10 | 8.74e10 |
| Vertical base reaction $RF_2$ (N) | 4.662e6 | 4.66e6 | 4.662e6 | 4.66e6 |
| Mass of the model (t) | 67.45 | 67.41 | – | – |
| **LBA load factor $R_{cr}$** | **2.9009** | **2.901** | **1.4018** | **1.401** |
| Height of the largest buckle | 8138 mm, S112 | 8138 mm, S112 | 23881 mm, S106 | S106 |

All 20 LBA eigenvalues (the first 10 modes of each load case) agree with the paper within 0.07 %.

### 4.2 Nonlinear analyses (paper mesh, 266,513 elements)

| Analysis | Load case | Dent | Ours | Paper | Difference |
|---|---|---|---:|---:|---:|
| MNA – plastic collapse | LC1 | – | 1.8092 | 1.807 | +0.12 % |
| GMNA – nonlinear, perfect | LC1 | – | 1.1675 | 1.167 | +0.04 % |
| GMNIA | LC1 | outward, class A (2.78 mm) | 1.0611 | 1.061 | +0.01 % |
| GMNIA | LC1 | inward, class A (2.63 mm) | 1.0544 | 1.056 | −0.15 % |
| GMNIA | LC1 | outward, class B (4.63 mm) | 0.9267 | 0.928 | −0.14 % |
| GMNIA | LC1 | outward, class C (7.41 mm) | 0.8201 | 0.823 | −0.35 % |
| MNA – plastic collapse | LC2 | – | 1.8700 | 1.868 | +0.11 % |
| GMNA – nonlinear, perfect | LC2 | – | 1.2555 | 1.256 | −0.04 % |
| GMNIA | LC2 | outward, class A (2.78 mm) | 1.1326 | 1.131 | +0.14 % |

For LC2 the dent shape is also the LC1 buckling mode, as in the paper (the LC2 mode is a twisting pattern that
the paper considers unrealistic as a real dent).

![Dent depth against strength](figures/chart_dent_vs_strength.png)

![Load against top deflection](figures/chart_load_deflection.png)

All curves follow the same straight line until the shell buckles; the bigger the dent, the earlier the peak.
The class C run was followed far past the peak: the load drops in steps as the wall folds
(the arc-length method can trace this "snap-back").
The load–deflection data of every run is in `post_figures/curve_<run>.csv`.

**What the collapse looks like** (class C, colour = plastic strain):

![Four stages of the collapse, from peak load to a folded wall](figures/tower_collapse_4_stages.png)

At the peak (load factor 0.82) almost nothing can be seen from outside. After the peak a fold forms at the dent and
grows around the tower while the load drops, down to a load factor of 0.12 in the last picture. The model has no
self-contact, so the last stage only shows the shape of the folds.

Video: [`figures/tower_collapse_animation.mp4`](figures/tower_collapse_animation.mp4) (8 s).

![The dent shape: first buckling mode of the tower segment](figures/tower_dent_shape.png)
*The starting dent: the first buckling mode, about 8 m above the base (drawn 300 × larger).*

### 4.3 Coarse mesh (load case LC1)

The same GMNA and GMNIA runs were repeated on the coarser mesh (67,208 elements instead of 266,513).
The dent shape is the first buckling mode of the coarse mesh (LBA 2.927, buckle at 8.16 m, Strake 112), scaled with
the same rule: 2.776 / 4.628 / 7.410 mm for class A / B / C.

| Analysis | Paper | Paper mesh (266,513) | Coarse mesh (67,208) | Run time paper mesh → coarse mesh |
|---|---:|---:|---:|---|
| GMNA – perfect | 1.167 | 1.1675 (+0.04 %) | 1.1789 (+1.02 %) | 95 → 13 min |
| GMNIA, class A | 1.061 | 1.0611 (+0.01 %) | 1.0568 (−0.40 %) | 108 → 14 min |
| GMNIA, class B | 0.928 | 0.9267 (−0.14 %) | 0.9158 (−1.31 %) | 72 → 24 min |
| GMNIA, class C | 0.823 | 0.8201 (−0.35 %) | 0.8059 (−2.07 %) | 486 * → 22 min |

\* The paper-mesh class C run was followed far past the peak for the video; the coarse runs were stopped at the peak.

- **Four times fewer elements, 3 to 8 times faster per run, and at most 2.1 % away from the paper.**
- Perfect tower: the coarse mesh is a little too strong (+1.0 %).
- Dented tower: the coarse mesh is a little too weak, and the error grows with the dent (−0.4 % A, −1.3 % B,
  −2.1 % C). There are fewer elements across the dent and across the fold that forms.
- **The design conclusion does not change:** class A gives 1.057 (coarse) and 1.061 (paper mesh); both are below
  the 1.1 the check needs.
- So a coarse mesh is good for quick studies, but the final numbers need the fine mesh.

## 5. What the results mean

1. **Linear buckling hugely overestimates the strength.** The perfect elastic shell would buckle at 2.90 × the
   design load (LBA), but with yielding and large deformations the perfect tower carries only **1.17 ×** (GMNA).
2. **Small dents matter a lot.** Compared with the perfect tower, the strength drops by about
   **9 %** with a class A dent (2.8 mm), **21 %** with class B (4.6 mm) and **30 %** with class C (7.4 mm) –
   in a wall that is 15 mm thick.
3. **An inward dent is a little worse than an outward one**, even though its calibrated size is smaller
   (1.054 against 1.061).
4. **The design check.** With the standard's partial factor $\gamma_{M1} = 1.1$ (and $k_{GMNIA} = 1$, as assumed
   in the paper), the segment passes if the GMNIA load factor is at least 1.1. Under **LC1 even class A fails**
   (1.061 < 1.1); under **LC2 class A passes** (1.133 ≥ 1.1). This is the same conclusion as the paper.
   *Note: the paper states that this tower segment was designed for illustration only and was never built.*

## 6. Checks

| Check | Result |
|---|---|
| Same mesh as the paper | 266,513 elements, exactly the paper's count |
| Mesh with half the elements in each direction (67,208) | LBA +0.90 % (LC1), +0.84 % (LC2); GMNA and GMNIA (LC1) within 2.1 % of the paper – the paper mesh is needed for sub-0.4 % agreement (Section 4.3) |
| Base reactions against the applied loads | moment +0.01 %, vertical force +0.04 % |
| Mass against the paper | 67.45 t vs 67.41 t (+0.05 %) |
| Abaqus 2024 against Abaqus 2025 | LA and LBA identical to all printed digits |

## 7. What went wrong on the way (and how it was fixed)

| Problem | Cause | Fix |
|---|---|---|
| Strakes 112–115 got one thickness | the four cylinders have the same radius, so the revolve made one face | cut the shell at every joint with a datum plane |
| "Some regions cannot be meshed with the mapped technique" | structured meshing refused the conical faces | automatic fallback: structured → sweep → free |
| Crash (segmentation fault) when reading the mass | `getMassProperties()` on the large model | read the mass from the `.dat` file instead |
| `*IMPERFECTION` could not be used | the buckling mode is not written to the `.fil` file with the default (SIM) solver in Abaqus 2024/2025 | write the dent directly into the node coordinates of the input file |
| No eigenvalues with 4 requested modes | Lanczos found no positive eigenvalue in the small search range | reuse the 10-mode LBA result of Step 1 |
| Scripts overwritten | the whole job folder was copied back from the server | rule: scripts go to the server, only `results*` folders come back |
| Riks runs kept going after the peak (up to 300 increments, 8 h) | the solver follows the collapse path | the peak is stored early; a finished run can be stopped by hand without losing the result |

## 8. How to run

| Step | Files | What it does | Time on 2 cores |
|---|---|---|---|
| 1 | `tower_benchmark_LA_LBA.py`, `run_step1_LA_LBA.bat` | LA + LBA, two meshes, two load cases → `results_2024/` | about 30 min |
| 2 | `tower_benchmark_step2_nonlinear.py`, `run_step2_nonlinear.bat` | MNA, GMNA, 5 × GMNIA → `results_step2/` (needs Step 1) | 1–8 h per run, about 25 h in total |
| 2b | `tower_benchmark_mesh050_nonlinear.py`, `run_mesh050_ALL.bat` (runs + watcher) | coarse-mesh check: GMNA + GMNIA A, B, C, LC1, 67,208 elements → `results_mesh050/` (needs Step 1) | 13–24 min per run |
| 3 | `make_post_figures.py`, `run_post_figures.bat` | pictures and load–deflection curves from the result files | a few minutes |
| 4a | `make_tower_picture.py` | combines three Abaqus pictures into `figures/tower_buckle_and_collapse.png`: `python make_tower_picture.py post_figures figures/tower_buckle_and_collapse.png` | seconds |
| 4b | `make_charts.py` | the three charts in `figures/` from the result tables and curves (Python with matplotlib): `python make_charts.py . figures` | seconds |

Every `.bat` file calls Abaqus 2024 (`abq2024hf9`). Large Abaqus files (`.odb`, `.dat`, …) are not stored in this repository.

## 9. What AI did and what I did

The Abaqus Python scripts were written with an AI assistant (Claude).
I defined the steps and the checks, ran every analysis, compared every number with the paper,
and decided how each problem in Section 7 was fixed.

## 10. References

1. A.J. Sadowski, M. Seidel (2023). *8-MW wind turbine tower computational shell buckling benchmark. Part 2: Detailed reference solution.* Engineering Failure Analysis 148, 107133. Open access (CC BY 4.0).
2. A.J. Sadowski, M. Seidel, H. Al-Lawati et al. (2023). *8-MW wind turbine tower computational shell buckling benchmark. Part 1: An international "round-robin" exercise.* Engineering Failure Analysis 148, 107124. Open access (CC BY 4.0).
3. prEN 1993-1-6 / EN 1993-1-6. *Eurocode 3 – Design of steel structures – Part 1-6: Strength and stability of shell structures.*

All figures in this folder are my own, made from my own results.

*Author: Amer Riaz Ghazi – mechanical engineer, PhD researcher in nonlinear finite element simulation.*
