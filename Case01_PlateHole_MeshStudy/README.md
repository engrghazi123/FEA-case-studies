# Case 01 – Plate with a hole: stress concentration and mesh convergence, checked against Peterson

## Problem
A flat steel plate with a central circular hole is pulled with a uniform stress.
The hole raises the local stress. How well does the FE model reproduce the textbook
stress concentration factor, and how fine must the mesh be?

| Item | Value |
|------|-------|
| Plate width $W$ | 100 mm |
| Plate length $L$ | 300 mm |
| Hole diameter $d$ | 20 mm ( $d/W = 0.2$ ) |
| Thickness $t$ | 1 mm |
| Applied stress $\sigma$ | 100 MPa |
| Material | Steel, $E = 210\,000$ MPa, $\nu = 0.3$, linear elastic |

## Model
- Quarter model with two symmetry lines, 2D plane stress.
- Elements: CPS8R (8-node, reduced integration).
- The plate is split into three four-sided regions, so the mesh is a clean structured mesh,
  finer close to the hole (bias ratio 8 in the radial direction).

## Check
Net-section stress: $\sigma_{\text{net}} = \sigma \, W / (W - d) = 125$ MPa.

FE stress concentration factor: $K_{t,\text{net}} = \sigma_{\max} / \sigma_{\text{net}}$,
where $\sigma_{\max}$ is the hoop stress at the edge of the hole (S22 at $x = d/2,\ y = 0$).

Textbook values for $d/W = 0.2$:
- Peterson (Howland data fit): $K_{t,\text{net}} = 3.00 - 3.13\,(d/W) + 3.66\,(d/W)^2 - 1.53\,(d/W)^3 = 2.508$
- Heywood: $K_{t,\text{net}} = 2 + (1 - d/W)^3 = 2.512$

Extra checks in every run:
- **Equilibrium:** the sum of the reaction forces on the symmetry line must equal the applied load.
- **Side of the hole:** the stress there should be close to $-\sigma$ (compression).

## Mesh study
The script runs 8 meshes, from 4 to 48 elements on the quarter hole edge, and writes one row per mesh to
`results/mesh_study_results.csv`. A mesh is called converged when its $K_t$ is within 0.5 % of the finest mesh.

## How to run
```
abaqus cae noGUI=plate_hole_mesh_study.py
```
or double-click `run_case01.bat`. Results go to `results/`.

Part 2 (plate length and hole size): `abaqus cae noGUI=plate_hole_param_studies_v3.py` (final hole-size study; the plate-length study is in `plate_hole_param_studies.py` with `RUN_STUDY_A = True`).

Optional extras after the mesh study:
- `abaqus cae noGUI=make_pictures.py` (or `run_pictures.bat`): clean stress pictures of the full plate and the hole.
- `python make_chart.py`: the convergence chart `results/case01_convergence.png` (needs matplotlib).

## Result and decision

![Convergence of the stress concentration factor](results/case01_convergence.png)

![Stress along the load around the hole, mesh with 32 elements on the quarter hole](figures/pic_C01_hole_mesh_s22.png)

*Stress along the load (S22, MPa), quarter model mirrored to the full hole, mesh with 32 elements on the quarter hole.
The highest stress is at the sides of the hole, across the load; above and below the hole the stress is close to zero.
The colours use the values inside the elements (up to 309.5 MPa, 0.2 mm from the edge); the $K_t$ in the table uses
the value at the hole edge (315.2 MPa).*

| Elements on quarter hole | Elements in model | $K_{t,\text{net}}$ (FE) | Difference to finest mesh |
|---:|---:|---:|---:|
| 4  | 24   | 2.562 | +1.60 % |
| 6  | 54   | 2.537 | +0.62 % |
| 8  | 96   | 2.528 | +0.23 % |
| 12 | 216  | 2.522 | +0.02 % |
| 16 | 384  | 2.522 | −0.01 % |
| 24 | 864  | 2.521 | −0.02 % |
| 32 | 1536 | 2.522 | −0.01 % |
| 48 | 3456 | 2.522 | reference |

- **Converged value:** $K_{t,\text{net}} = 2.522$ (peak stress 315.2 MPa).
  This is **+0.54 % above Peterson** (2.508) and **+0.39 % above Heywood** (2.512).
- **Mesh needed:** 8 elements on the quarter hole edge are already within 0.25 % of the finest mesh;
  12 elements are within 0.03 %. The coarsest mesh (4 elements) over-predicts by 1.6 %.
- **Equilibrium:** the reaction forces add up to the applied load (5000 N) with no measurable error in all 8 runs.
- **Side of the hole:** the stress there is $-1.12\,\sigma$ (compression). Theory for an infinitely wide plate gives
  $-1.0\,\sigma$; this plate is finite, so an exact match is not expected. Not checked further.
- **Open point (answered in part 2 below):** the remaining 0.4–0.5 % gap to the textbook values does not get smaller
  with a finer mesh. Is it caused by the plate length? → No, see part 2.

**Decision:** for this geometry, a CPS8R mesh with about 12 elements on a quarter of the hole gives a
mesh-independent stress concentration factor that agrees with the textbook values within about 0.5 %.

## Part 2 – Plate length and hole size

### Plate length (d/W = 0.2, converged mesh)
| L/W | 2 | 3 | 4 | 6 | 9 |
|---|---:|---:|---:|---:|---:|
| $K_{t,\text{net}}$ | 2.5242 | 2.5215 | 2.5215 | 2.5215 | 2.5215 |

From $L/W = 3$ the result does not change at all. **The plate length is not the cause of the 0.5 % gap.**
The gap comes from the textbook formulas themselves (they are curve fits).

### Hole size (L/W = 9, 32 elements on a quarter hole)

![FE vs Peterson and Heywood](results_studies/case01_dw_study.png)

| d/W | 0.05 | 0.10 | 0.15 | 0.20 | 0.25 | 0.30 | 0.35 | 0.40 | 0.45 | 0.50 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| $K_{t,\text{net}}$ FE | 2.858 | 2.732 | 2.620 | 2.522 | 2.437 | 2.364 | 2.302 | 2.250 | 2.209 | 2.177 |
| vs Peterson (%) | +0.19 | +0.37 | +0.48 | +0.54 | +0.60 | +0.61 | +0.63 | +0.66 | +0.73 | +0.82 |
| vs Heywood (%) | +0.02 | +0.11 | +0.24 | +0.38 | +0.62 | +0.87 | +1.18 | +1.55 | +1.97 | +2.42 |

- **FE agrees with Peterson within 0.2–0.8 % over the whole range.** Heywood's simpler formula drifts away for large holes (up to 2.4 %).
- **Mesh check:** a 2× finer mesh (64 elements on a quarter hole) changes $K_t$ by only −0.05 % ($d/W = 0.3$) and −0.09 % ($d/W = 0.5$). Every point is mesh-independent.
- **Equilibrium:** reaction forces equal the applied load in every run.

### What went wrong on the way (and how it was found)
1. The script's first "converged" rule (change < 1 % between two meshes) was too weak – it called a mesh converged that was still 0.6 % off. Changed to "within 0.5 % of the finest mesh".
2. The first hole-size study gave $K_{t,\text{gross}} = 2.977$ for the smallest hole – **below 3.0, which is impossible** for a plate of finite width. Cause: the elements next to small holes were too long in the radial direction. Fixed by keeping the element proportions at the hole the same for every hole size.
3. A 2× finer-mesh check then showed that large holes still moved by 0.4 %. Fixed by running all hole sizes with a 2× finer mesh; the final check changes the result by less than 0.1 %.

## What AI did / what I checked
- **AI (Claude):** wrote the Abaqus Python scripts (geometry, mesh and parameter studies, result extraction, CSV output, pictures), the chart scripts, and drafted this README.
- **Me:** chose the problem and the checks, reviewed the script, ran the analyses, checked the results
  against the textbook values and the equilibrium check.

## References
- W. D. Pilkey, D. F. Pilkey, *Peterson's Stress Concentration Factors*, Wiley.
- R. B. Heywood, *Designing by Photoelasticity*, Chapman & Hall, 1952.
