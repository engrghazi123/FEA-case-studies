# Case 01 – Plate with a central hole: FE vs. textbook stress concentration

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
`results/mesh_study_results.csv`. The mesh is called converged when $K_t$ changes by less than 1 % from one
mesh to the next.

## How to run
```
abaqus cae noGUI=plate_hole_mesh_study.py
```
or double-click `run_case01.bat`. Results go to `results/`.

## Result and decision
*Pending – the analysis has not been run yet.*

## What AI did / what I checked
- **AI (Claude):** wrote the Abaqus Python script (geometry, mesh study loop, result extraction, CSV output).
- **Me:** chose the problem and the checks, reviewed the script, ran the analyses, checked the results
  against the textbook values and the equilibrium check.

## References
- W. D. Pilkey, D. F. Pilkey, *Peterson's Stress Concentration Factors*, Wiley.
- R. B. Heywood, *Designing by Photoelasticity*, Chapman & Hall, 1952.
