# Case 09 – P91 steam pipe at 650 °C: creep stress redistribution verified against the textbook solution

**Short version:** a P91 steam pipe at 650 °C under constant pressure. At first the highest hoop stress is at the **inside** of the wall. As the steel creeps, the stress moves to the **outside**: after about 3 000 hours the inner stress has dropped from 39.9 to 23.0 MPa and the outer stress has risen from 23.3 to 35.0 MPa (final steady state 22.9 and 35.5 MPa). The final (steady-state) stresses from Abaqus match the textbook solution within **0.04 %**. There is also one point in the wall, the **skeleton point**, where the stress hardly depends on the creep law at all.

![Stress moves through the wall](figures/chart_creep_redistribution.png)

![FE vs closed form](figures/chart_creep_vs_closed_form.png)

![Hoop stress in the pipe wall at the start and after 100 000 h](figures/pic_C09_hoop_start_vs_100000h.png)

*Hoop stress (MPa) from the Abaqus run CREEP_P91, the axisymmetric model shown as a full ring, same colour scale.
At the start (elastic) the highest stress is at the inside (39.9 MPa); after 100 000 h it is at the outside
(35.5 MPa), and the inside has dropped to 22.9 MPa.*

---

## 1. The problem

| Item | Value | Source |
|---|---|---|
| Pipe | outer diameter 355.6 mm, wall 63.5 mm → inner radius $a$ = 114.3 mm, outer radius $b$ = 177.8 mm | Zhao, Gong, Wang & Li (2016), closed-end P91 pipe |
| Load | internal pressure $p$ = 16.55 MPa, closed ends | same |
| Creep law | Norton: $\dot\varepsilon = A\,\sigma^n$, $A = 1.09\times10^{-20}$, $n = 8.462$ ($\sigma$ in MPa, time in hours), P91 at 650 °C | Hyde et al. (2014), Table 2 (the "no damage" part of their model) |
| Elasticity | $E$ = 167 500 MPa, $\nu$ = 0.3 | P91 at **600 °C** (Materials at High Temperatures, 2023). At 650 °C $E$ is a little lower; this changes only *how fast* the stresses move, not the final steady state |
| What-if materials | $n$ = 1, 3, 5, with $A_n = A\cdot 30^{\,8.462-n}$ (same creep rate as P91 at 30 MPa) | chosen, to show the effect of $n$ |

## 2. The textbook answer (steady state)

When the creep has fully redistributed the stresses, a closed-end thick pipe with Norton creep has, with $x = (b/r)^{2/n}$ and $D = (b/a)^{2/n} - 1$:

$$\sigma_r = -p\,\frac{x-1}{D}, \qquad \sigma_\theta = p\,\frac{\left(\frac{2}{n}-1\right)x + 1}{D}, \qquad \sigma_z = \frac{\sigma_r+\sigma_\theta}{2}$$

For $n = 1$ this is exactly the elastic (Lamé) solution.

## 3. The model (written by a Python script, no CAE)

- Axisymmetric strip of the wall, CAX8R elements, 20 elements through the wall (40 for the mesh check), 2 elements high.
- Inner face: pressure $p$. Bottom: no axial movement. Top: the closed-end pull ($p\,a^2/(b^2-a^2)$ = 11.66 MPa), and the top is kept flat with an equation constraint, like a long pipe.
- Step 1: elastic. Step 2: creep (`*VISCO`) for 100 000 hours. Stresses saved at 0.1, 1, 3, 10, 30, 100, 300, 1 000, 3 000, 10 000, 30 000 and 100 000 h.
- Abaqus 2024 on a server, 1 core per run, about 20–30 s per run.

## 4. Results

### 4.1 Check against the textbook (at 100 000 h)

| Run | Elements through wall | Largest error, hoop | radial | axial | Hoop inner (exact) | Hoop outer (exact) |
|---|---|---|---|---|---|---|
| n = 1 | 20 | 0.035 % | 0.035 % | 0.000 % | 39.85 (39.86) | 23.31 (23.31) |
| n = 3 | 20 | 0.005 % | 0.015 % | 0.010 % | 26.70 (26.69) | 32.21 (32.21) |
| n = 5 | 20 | 0.008 % | 0.012 % | 0.010 % | 24.32 (24.32) | 34.25 (34.25) |
| **P91, n = 8.462** | 20 | 0.008 % | 0.010 % | 0.009 % | 22.90 (22.90) | 35.54 (35.54) |
| P91, fine mesh | 40 | 0.002 % | 0.003 % | 0.003 % | 22.90 (22.90) | 35.54 (35.54) |

(Errors as % of the mean hoop stress $p\,a/t$ = 29.79 MPa. Stresses in MPa.)

A second solver (CalculiX 2.21, same creep law and loads, a coarser mesh of 10 elements through the wall) gave the same steady state: its hoop stresses are within 0.006 MPa of the closed form at every integration point, for n = 1, 3 and 8.462. Input files, check script and results: [`calculix_check/`](calculix_check/) (`calculix_vs_closed_form.csv`).

### 4.2 How the stress moves (P91)

| Time (h) | 0 | 30 | 300 | 1 000 | 3 000 | 100 000 |
|---|---|---|---|---|---|---|
| Hoop stress, inner wall (MPa) | 39.9 | 35.2 | 27.0 | 23.8 | 23.0 | 22.9 |
| Hoop stress, outer wall (MPa) | 23.3 | 24.0 | 27.2 | 31.6 | 35.0 | 35.5 |

### 4.3 The skeleton point

The steady-state hoop stress lines for all $n$ cross near **r = 143.5 mm**, 46 % of the way through the wall. There the hoop stress is **29.6 MPa** for every $n$ (29.56 to 29.73 MPa). Engineers use this skeleton-point stress as a representative stress in creep life checks, because it hardly depends on $n$, the material constant that is hardest to know exactly.

## 5. What it means

- In a hot pipe, the elastic stress analysis is **not** the end of the story. The highest stress moves from the inside to the outside of the wall during the first few thousand hours of service, which is short compared with a plant life of 100 000+ hours.
- The FE model reproduces the textbook steady state almost exactly, so the same set-up can be trusted for cases without a closed-form answer (bends, branches, welds).

## 6. Limits

- Only **secondary (steady) creep** with the Norton law. No primary creep, no damage, no rupture. Hyde et al. use a damage model on top of this law; the damage part is not included.
- $E$ is for 600 °C, while the creep data are for 650 °C (see section 1).
- A straight pipe far from welds and supports, constant pressure and temperature.

## 7. A bug that the closed-form check caught

The first run on the server gave an axial stress of 8.92 MPa instead of 11.66 MPa, even for $n = 1$. Reason: Abaqus reads at most 16 numbers per line of the input file. The list of top-face elements (20 or 40) was written on one line, so Abaqus dropped the elements after the 16th (with only a warning in the `.dat` file). The closed-end pull was applied to part of the top face only. The script now writes 8 numbers per line, and all checks pass. The wrong results are kept in `_archive/results_creep_bug_top_load`.

## 8. Files

| File | What it does |
|---|---|
| `creep_pipe.py` | Writes the input files, runs Abaqus, reads the stresses, compares them with the closed form → `results_creep/` |
| `run_creep_ALL.bat` | Starts part p1 ($n$ = 1, 3, 5), part p2 (P91, two meshes) and the watcher (server) |
| `auto_stop_stalled_creep.ps1/.bat` | Watcher: stops a run whose time steps become tiny or that stops writing progress |
| `make_creep_charts.py` | The two charts (Python 3 + matplotlib) |
| `results_creep/` | `creep_results_p1/p2.csv`, `creep_paths_p1/p2.csv` (stress through the wall at every saved time), run logs |

## 9. References

- Y. Zhao, J. Gong, X. Wang, Q. Li, *Creep behaviors calculated by varying material constants obtained from different stress regions for a closed-end P91 pipe*, High Temperature Materials and Processes 35(5) (2016) 441–447. https://doi.org/10.1515/htmp-2015-0002
- C.J. Hyde, W. Sun, T.H. Hyde, M. Saber, A.A. Becker, *Application of the Liu and Murakami damage model for creep crack growth predictions in power plant steels*, in: Computational and Numerical Simulations, IntechOpen (2014). https://doi.org/10.5772/57052
- *Materials at High Temperatures* (2023), P91 elastic and tensile data at 600 °C. https://doi.org/10.1080/09603409.2023.2276996
- The steady-state Norton solution for a thick cylinder is a classical result (e.g. F.K.G. Odqvist, *Mathematical Theory of Creep and Creep Rupture*, Oxford, 1966).

## 10. How this was made

The scripts, the checks and this report were written with an AI assistant (Claude), working from my instructions. I chose the case, ran every analysis in Abaqus myself, and checked the numbers against the closed-form solution and a second solver.
