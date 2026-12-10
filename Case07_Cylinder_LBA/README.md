# Case 07: Buckling of a perfect cylinder under axial compression, checked against the textbook

**Short version:** before trusting a shell model for a tower or a monopile, I checked it on the oldest test in shell buckling: a perfect cylinder under uniform axial compression. Abaqus gives the classical buckling stress to within **2.5 %** for 8 cylinders (r/t = 50 to 400, two kinds of end support). The mesh study settles at **1.002 × classical**. The same run also shows **why cylinders are so sensitive to small dents**: 11 different buckle shapes buckle within 1.9 % of the same load.

![FE vs classical](figures/chart_cyl_vs_classical.png)

![Mode cluster](figures/chart_cyl_mode_cluster.png)

| Mode 1: checkerboard buckle, 1252.3 MPa | Mode 13: ring-shaped buckle, 1271.4 MPa (1.0003 × classical) |
|---|---|
| ![Mode 1](figures/pic_C07_rt100_SS_mode01_checkerboard.png) | ![Mode 13](figures/pic_C07_rt100_SS_mode13_ring.png) |

*r/t = 100, simply supported ends. Red = outward, blue = inward; a buckling shape has no real size, so the shape is
enlarged. Two completely different buckles only 1.5 % apart in load: this is why real cylinders are so sensitive to
small dents.*

---

## 1. The textbook answer

For a long, perfect, thin cylinder under uniform axial compression, with a uniform membrane stress before buckling, the classical critical stress is

$$\sigma_{cl} = \frac{E\,t}{r\sqrt{3(1-\nu^2)}} = 0.605\,\frac{E\,t}{r} \quad (\nu = 0.3)$$

where $r$ is the mid-surface radius and $t$ the wall thickness. EN 1993-1-6 uses this value directly ($C_x = 1$) for cylinders of "medium" length, $1.7 < \omega \le 0.5\,r/t$, with $\omega = L/\sqrt{rt}$. All cylinders here have $\omega = 10$, so all are medium.

The classical theory also gives the length of one axial half-wave of the ring-shaped (axisymmetric) buckle:

$$\ell = \frac{\pi\sqrt{rt}}{[12(1-\nu^2)]^{1/4}} = 1.728\sqrt{rt}$$

## 2. The model (all written by a Python script, no CAE)

| Item | Value |
|---|---|
| Radius r (mid-surface) | 1000 mm |
| r/t | 50, 100, 200, 400 (t = 20, 10, 5, 2.5 mm) |
| Length L | $10\sqrt{rt}$ (1414, 1000, 707, 500 mm) |
| Steel | E = 210 GPa, ν = 0.3, elastic only (this is a pure buckling check) |
| Elements | S4 (full integration), regular mesh; S4R as a check |
| Mesh size | $\sqrt{rt}/N$ with N = 4, 6, 8, 12 elements per $\sqrt{rt}$ (N = 8 for the r/t sweep) |
| Supports | both ends: radial and circumferential movement fixed (cylindrical system); bottom also fixed axially, top free axially. **Clamped**: rotations fixed too. **Simply supported**: rotations free |
| Load | 1 MPa uniform axial compression on the top edge, so each eigenvalue *is* the critical stress in MPa |
| Analysis | Abaqus 2024 `*BUCKLE` (Lanczos), 20 eigenvalues |

## 3. Results

### 3.1 Mesh study (r/t = 100, clamped)

| Elements per $\sqrt{rt}$ | Elements | $\sigma_{cr}$ (MPa) | FE / classical |
|---|---|---|---|
| 4 | 10 080 | 1289.4 | 1.0145 |
| 6 | 22 560 | 1281.0 | 1.0079 |
| 8 | 40 320 | 1278.0 | 1.0055 |
| 12 | 90 240 | 1275.8 | 1.0038 |
| 8, S4R | 40 320 | 1278.5 | 1.0059 |

The error falls as about $1/N^{1.9}$, close to the $1/N^2$ expected for these elements. The fine-mesh limit (from the last three meshes) is **1.0023 × classical**. A second solver (CalculiX) gave 1.0008 on the 6-per-$\sqrt{rt}$ mesh.

### 3.2 All cylinders (N = 8)

| r/t | Clamped | Simply supported | Waves around (n) |
|---|---|---|---|
| 50 | 0.988 | 0.975 | 6 |
| 100 | 1.006 | 0.985 | 9 |
| 200 | 1.009 | 0.993 | 12 |
| 400 | 1.012 | 0.995 | 17 |

(FE / classical, first buckle shape.)

- **All within 2.5 %** of the classical value.
- **Clamped ends give about 1.5 % more** than simply supported ends. That is the expected direction: more restraint, higher buckling load.
- **The number of waves around the circumference grows as $\sqrt{r/t}$**: n / $\sqrt{r/t}$ = 0.85 to 0.90 for all four sizes. This is what the classical theory predicts, because the buckle size scales with $\sqrt{rt}$.

### 3.3 Many shapes, almost one load

For r/t = 100 (simply supported), the first 20 eigenvalues are **11 different buckle shapes** (each shape with waves around the circumference appears twice, the same shape turned around the axis). They all lie within **1.9 %** of each other, with 0 to 9 waves around the circumference.

One of them is exactly the **ring-shaped buckle of the classical theory** (n = 0): **1.0003 × classical**, with 6 axial half-waves of 167 mm. The theory says 173 mm for an infinitely long cylinder. This cylinder is 1000 mm long and the buckle must fit a whole number of half-waves: 1000 / 6 = 167 mm.

## 4. What it means

- The shell model, the supports and the load are right. The same modelling choices (shell elements, mesh about 8 per $\sqrt{rt}$) are used in my tower cases (Case 02 and Case 03).
- A perfect cylinder has **many different buckle shapes at almost the same load**. So a small dent of almost *any* shape can start buckling early. This is why real cylinders buckle well below $\sigma_{cl}$, and why design codes and nonlinear analyses (GMNIA) always add imperfections, such as dents or weld dips, to the model.

## 5. Limits

- Linear buckling (LBA) assumes a linear stress state before buckling. The fixed ends block the Poisson expansion, which disturbs the stress near the edges. A geometrically nonlinear analysis of the perfect cylinder (GNA) would give a slightly lower value. This is not included.
- Elastic only: the classical stresses here (318 to 2542 MPa) are far above the yield stress of real steel for the thick cylinders. This case checks the *elastic buckling* part of a model, not the strength of a real cylinder.
- Short cylinders ($\omega < 1.7$), where the ends raise the buckling load a lot, are not included.

## 6. Files

| File | What it does |
|---|---|
| `cyl_lba.py` | Writes the input files, runs Abaqus, reads the eigenvalues and the wave pattern of every shape → `results_cyl/` |
| `run_cyl_lba_laptop.bat` | Runs it (`abaqus python cyl_lba.py`), 4 cores, about 30 minutes for all 12 runs |
| `make_cyl_charts.py` | The two charts (Python 3 + matplotlib) |
| `make_cyl_pictures.py`, `run_cyl_pictures_laptop.bat` | Pictures of the buckle shapes |
| `results_cyl/` | `cyl_results.csv` (one line per run), `cyl_modes.csv` (20 eigenvalues per run), `summary.txt`, `run_log.txt` |

## 7. References

- S.P. Timoshenko and J.M. Gere, *Theory of Elastic Stability*, 2nd ed., McGraw-Hill, 1961 (classical buckling of cylinders under axial compression).
- EN 1993-1-6, *Eurocode 3: Design of steel structures – Part 1-6: Strength and stability of shell structures* (length domains, $C_x = 1$ for medium cylinders).
- O.K. Fajuyitan, A.J. Sadowski and M.A. Wadee, *Buckling of very short elastic cylinders with weld imperfections under uniform bending*, Steel Construction 10(3) (2017) 216–221 (summary of the classical value and the length domains).

## 8. How this was made

The scripts, the checks and this report were written with an AI assistant (Claude), working from my instructions. I decided what to test, ran every analysis in Abaqus myself, and checked the numbers against the formulas above and a second solver.
