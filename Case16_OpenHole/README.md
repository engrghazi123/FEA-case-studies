# Case 16 – Carbon/epoxy laminate with a hole: stress concentration vs. Lekhnitskii

**Status (5 Dec 2026): done** (6 plates, real ply stack check, mesh and width check).

**In one sentence:** I modelled a carbon/epoxy plate with a hole in Abaqus for five different ply stacks (and a steel
plate as a check) and compared the stress around the hole with the classic Lekhnitskii solution for a plate with
direction-dependent stiffness. The stress concentration factor goes from about 2.4 to 6.8 depending on the ply stack,
and Abaqus agrees with Lekhnitskii within 0.5 % at the peak for every plate, and follows the formula closely all the
way round the hole.

![Hoop stress around the hole, Abaqus vs Lekhnitskii](figures/chart_oh_hoop_stress.png)

---

## 1. Why this problem

Holes for bolts and rivets are everywhere in composite structures (aircraft skins, wind turbine blade roots, boat
hulls). Unlike in steel, where the peak stress at a round hole is always about 3 times the applied stress, in a
laminate it depends strongly on how the fibres are laid. Designers use the Lekhnitskii solution to estimate this
peak, and FE models to check it. This case checks a scripted FE model against the solution for five typical ply
stacks.

## 2. The problem and the solution

A plate with a circular hole (diameter $D$ = 6 mm) under tension $\sigma$ = 100 MPa along the $x$ direction (the 0°
fibre direction). The laminate behaves like a plate with stiffness values $E_x$, $E_y$, $\nu_{xy}$, $G_{xy}$, worked
out from the plies with classical laminate theory. For an infinite plate, Lekhnitskii gives the stress along the hole
edge (the hoop stress) at the angle $\theta$ from the load direction:

$$\frac{\sigma_\theta}{\sigma} = \frac{E_\theta}{E_x}\left[-k\cos^2\theta + (1+n)\sin^2\theta\right],
\qquad k=\sqrt{\frac{E_x}{E_y}}, \qquad n=\sqrt{2\,(k-\nu_{xy})+\frac{E_x}{G_{xy}}}$$

$$\frac{1}{E_\theta} = \frac{\sin^4\theta}{E_x} + \left(\frac{1}{G_{xy}} - \frac{2\nu_{xy}}{E_x}\right)\sin^2\theta\cos^2\theta + \frac{\cos^4\theta}{E_y}$$

At $\theta$ = 90° this gives $K_t = 1+n$; for steel ($k$ = 1, $n$ = 2) it gives the well-known $K_t$ = 3. For some
laminates the highest stress is not at 90° (see the ±45° plate below), so $K_t$ here is always the highest value along
the hole edge.

**Plies:** carbon/epoxy T300/5208 (Tsai & Hahn, 1980): $E_1$ = 181 GPa, $E_2$ = 10.3 GPa, $\nu_{12}$ = 0.28,
$G_{12}$ = 7.17 GPa, ply thickness 0.125 mm, 8 plies (1 mm).

| Plate | Ply stack | $E_x$ (GPa) | $E_y$ (GPa) | $\nu_{xy}$ | $G_{xy}$ (GPa) |
|---|---|---:|---:|---:|---:|
| steel (check) | – | 210 | 210 | 0.30 | 80.8 |
| fibres along the load | [0]8 | 181.0 | 10.3 | 0.280 | 7.17 |
| fibres across the load | [90]8 | 10.3 | 181.0 | 0.016 | 7.17 |
| cross-ply | [0/90]2s | 96.0 | 96.0 | 0.030 | 7.17 |
| quasi-isotropic | [0/45/−45/90]s | 69.7 | 69.7 | 0.296 | 26.9 |
| angle-ply | [45/−45]2s | 25.1 | 25.1 | 0.747 | 46.6 |

## 3. The model (Abaqus 2024, fully scripted)

| Item | Value |
|---|---|
| Plate | width $W$ = 20 $D$ = 120 mm, length 2 $W$ = 240 mm, thickness 1 mm |
| Model | quarter plate (two symmetry planes through the hole centre); the script writes the mesh itself: rays from the hole edge to the outer square, very small elements at the hole edge (8-node quadrilaterals) |
| Mesh | normal: 2 112 elements (48 around the quarter hole); coarse 552, fine 8 064 |
| "2D" model | plane stress CPS8R with the laminate's stiffness values: the same plate as in the Lekhnitskii solution |
| "Shell" model | shell S8R with the real stack of 8 plies (`*Shell Section, composite`), for the cross-ply, quasi-isotropic and angle-ply plates |
| Load | tension 100 MPa on the far end (nodal forces), linear analysis |
| Reading | stress at every node of the hole edge (average of the elements around it), turned into the hoop stress in two ways: my own formula and Abaqus' cylindrical system; they agree exactly |

## 4. Results

### 4.1 Peak stress (stress concentration factor)

![Kt per laminate](figures/chart_oh_kt.png)

![Stress around the hole for four plates](figures/pic_C16_hole_four_plates_s11.png)

*Stress along the load (S11) around the hole, same colour scale (0–700 MPa) for all four plates, normal mesh.
Steel and the quasi-isotropic laminate look the same (both $K_t$ = 3.01). With the fibres along the load the high
stress sits in a very thin band at the hole edge ($K_t$ 6.68 on this mesh, 6.76 on the fine mesh in the table). For
[45/−45]2s the highest hoop stress is at 56° from the load direction, not at the side of the hole.*

| Plate | Abaqus $K_t$ | Lekhnitskii $K_t$ | Difference | Largest difference along the hole (% of $K_t$) |
|---|---:|---:|---:|---:|
| steel (check) | 3.010 | 3.000 | +0.32 % | 0.3 |
| [0]8 (fine mesh) | 6.757 | 6.750 | +0.09 % | 0.8 |
| [90]8 | 2.382 | 2.372 | +0.43 % | 5.6 \* |
| [0/90]2s | 4.905 | 4.915 | −0.21 % | 0.6 |
| quasi-isotropic | 3.010 | 3.000 | +0.32 % | 0.3 |
| [45/−45]2s | 2.967 at 56° | 2.958 at 55° | +0.31 % | 1.1 |

\* For [90]8 the largest difference is at about 7°, where the hoop stress changes very fast (from −4.2 to −3 in a few
degrees); at the peak the agreement is 0.4 %.

- The fibre direction changes the peak stress more than two times: **6.8** with the fibres along the load, **2.4**
  across it. Fibres along the load make the plate very stiff in that direction, and the load has to flow round the
  hole through the soft material at its side.
- The quasi-isotropic laminate behaves exactly like steel ($K_t$ = 3), as theory says.
- For **[45/−45]2s** the highest stress is at about **55°**, not at the side of the hole (90°, where it is only 2.0).
  A check that looks only at 90° would miss it.

### 4.2 Real ply stack vs one plate

The shell models with all 8 plies give the same laminate-average stress as the 2D plate to 3–4 digits (cross-ply 4.905,
quasi-isotropic 3.010, angle-ply 2.967 at 56°). For in-plane loads only the laminate stiffness matters, so this is
expected; it confirms the laminate stiffness values used in the 2D model and in the formula.

### 4.3 Mesh and plate width

![Mesh and width check](figures/chart_oh_mesh.png)

- **Quasi-isotropic:** the coarse mesh is already converged (+0.38 / +0.32 / +0.31 %). The remaining +0.3 % is the
  plate width: for an isotropic plate with $D/W$ = 0.05, Heywood's formula gives
  $K_{t} = \left[2 + (1-D/W)^3\right]/(1-D/W) = 3.008$, i.e. +0.25 %.
- **[0]8** has the sharpest peak and needs the fine mesh: −3.4 % (coarse), −1.0 % (normal), +0.09 % (fine).
- **Plate width:** the [0]8 plate twice as wide (40 $D$, same mesh around the hole) gives a 0.5 % lower $K_t$, so at
  20 $D$ the finite width adds about +0.5 % to the peak. With the fine mesh the infinite-plate value would then be
  about 0.4 % below Lekhnitskii.

## 5. What it means

1. **The scripted laminate model reproduces Lekhnitskii within 0.5 %** for all five ply stacks, including the angle of
   the peak for the ±45° plate.
2. **The ply stack decides the stress concentration** (2.4 to 6.8 here). A quasi-isotropic stack gives the steel value
   of 3; a stack with many 0° plies gives much more.
3. **Check the whole hole edge,** not only the point at 90°.
4. **Mesh:** for strongly direction-dependent laminates (many plies in one direction) the mesh at the hole matters:
   48 elements on a quarter of the hole give −1 %, 96 elements +0.1 %; for the quasi-isotropic plate 24 are enough.

## 6. Limits

- Linear elastic laminate-average stress only. The stress in each ply, the stresses between the plies at the hole
  edge (which can start delamination) and the failure strength of the plate with a hole (which is lower than
  $K_t$ suggests, because composites redistribute stress near a hole) are not part of this case.
- Thin plate, in-plane tension only, no bolt in the hole.

## 7. What went wrong on the way

| Problem | Cause | Fix |
|---|---|---|
| First test run stopped in the input check | a direction-dependent material (`type=LAMINA`) in 2D elements needs an explicit material direction system | `*Orientation` with the global x and y axes added |
| Shell models right at 0° and 90° but wrong in between (e.g. 0.5 instead of 1.0 at 45°) | for shells Abaqus stores the section forces in the order SF1, SF2, SF6, SF3, …; the script took the 3rd value as the shear force SF3 | components read by name; a second, independent reading in Abaqus' cylindrical system added as a check |

## 8. Files

| File | What it does |
|---|---|
| `open_hole_study.py` | laminate theory, Lekhnitskii, mesh, input files, runs Abaqus, reads the hole stress (`abaqus python open_hole_study.py`) |
| `run_L16_TEST.bat`, `run_L16_ALL.bat` | one quick test run / all 14 runs (skips finished runs) |
| `make_L16_charts.py` | the 3 charts (normal Python with pandas and matplotlib) |
| `results_openhole/openhole_results.csv` | one line per run: $K_t$ from Abaqus and Lekhnitskii, angle of the peak, differences, far-field stress |
| `results_openhole/<job>_hole.csv` | hoop stress / applied stress along the hole edge, Abaqus and Lekhnitskii |
| `figures/` | the charts |

Large Abaqus files (`.odb`, `.inp`, …) are not stored in this repository.

## 9. What AI did and what I did

The laminate theory, the mesh generator, the input files, the comparison and the charts were written with an AI
assistant (Claude). I chose the case, ran every analysis on my laptop and checked the results.

## 10. References

1. S.G. Lekhnitskii (1968). *Anisotropic Plates.* Gordon and Breach, New York (translated from the 2nd Russian edition).
2. S.W. Tsai, H.T. Hahn (1980). *Introduction to Composite Materials.* Technomic, Lancaster PA (T300/5208 ply data).
3. R.B. Heywood (1952). *Designing by Photoelasticity.* Chapman & Hall, London (finite-width correction for a hole).
