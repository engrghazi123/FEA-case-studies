# Case 15 – Corroded pipeline: burst pressure by elastic-plastic FE vs. DNV-RP-F101

**Status (4 Dec 2026): done** (7 pipes + mesh check).

**In one sentence:** I modelled a steel pipe (API 5L X65, 508 mm × 12.7 mm) with a corrosion patch on the outside in
Abaqus, raised the internal pressure until the wall could not carry more, and compared this burst pressure with the
DNV-RP-F101 equation that pipeline engineers use for corrosion. Abaqus is 12–16 % higher than DNV for most patches
(25 % for the deepest patch), and 7 % higher for the pipe without corrosion. The DNV equation is therefore on the safe
side for every case here, and it follows the Abaqus trends with patch length and depth well.

![Burst pressure, Abaqus vs DNV-RP-F101](figures/chart_bp_vs_dnv.png)

| Patch 50 % of the wall, 200 mm long: burst at 22.25 MPa | Patch 75 % of the wall, 200 mm long: burst at 15.19 MPa |
|---|---|
| ![d/t 0.5](figures/pic_C15_D50_L200_patch_peak_peeq.png) | ![d/t 0.75](figures/pic_C15_D75_L200_patch_peak_peeq.png) |

*Plastic strain (PEEQ, colour scale 0–0.10) at the burst pressure (the peak of the pressure curve), quarter model shown
mirrored. With the 50 % patch the thin wall under the patch yields in two bands along its long edges; with the 75 %
patch almost the whole floor yields. The highest values sit at the sharp corners of the model patch (a real corrosion
pit is rounded), so they are local; the burst comes from the whole thin ligament yielding.*

---

## 1. Why this problem

Corrosion makes the pipe wall thinner in a local area. The operator then has to decide: can the pipe keep its
operating pressure, must the pressure be lowered, or must the pipe be repaired? The usual tool is a closed-form
equation such as DNV-RP-F101 (or ASME B31G). These equations were fitted to burst tests and to finite element results.
This case checks the equation against a scripted 3D elastic-plastic model over a range of patch lengths and depths.

## 2. The DNV-RP-F101 equation (Part B, single defect, internal pressure only)

The capacity (failure pressure, without safety factors) of a pipe with one longitudinal corrosion defect of depth $d$
and length $L$:

$$P_f = \frac{2\,t\,f_u}{D-t}\;\frac{1-d/t}{1-\dfrac{d/t}{Q}}, \qquad Q = \sqrt{1+0.31\left(\frac{L}{\sqrt{D\,t}}\right)^2}$$

and for the pipe without corrosion $P_f = 2\,t\,f_u/(D-t)$. Here $D$ = outer diameter, $t$ = wall thickness,
$f_u$ = tensile strength. The equation does not use the patch width. (The DNV document is not copied here; see the
reference list.)

## 3. The model (Abaqus 2024, fully scripted)

| Item | Value |
|---|---|
| Pipe | $D$ = 508 mm (20 inch), $t$ = 12.7 mm ($D/t$ = 40) |
| Steel | API 5L X65: SMYS 448 MPa, SMTS 531 MPa, $E$ = 207 GPa, $\nu$ = 0.3 |
| True stress–strain curve | $\sigma = 449\,(1+\varepsilon_p/0.00329)^{0.0775}$ MPa, through the yield stress and through the true tensile strength 573.5 MPa at the uniform strain (engineering uniform strain 8 %, **my pick**), up to $\varepsilon_p$ = 1.0 |
| Corrosion patch | on the outside, flat bottom, rectangular: width 100 mm around the pipe, length $L$ along the pipe, depth $d$ |
| Model | quarter model (two symmetry planes through the patch centre); modelled half-length = $L/2 + 1.5D$ |
| Mesh | 20-node bricks with reduced integration (C3D20R), small elements in and around the patch; 3 272 elements (8 through the wall); fine mesh 11 052 elements |
| Loads | internal pressure on the inner surface + axial pull of a closed pipe end |
| Solution | arc-length method (Riks) with large deformation (nlgeom); the peak of the pressure curve is the burst pressure |

The script `corroded_pipe_study.py` writes the mesh and the input files, runs Abaqus, reads the pressure at every
increment from the `.msg` file and writes `results_burst/burst_results.csv` and one `_curve.csv` per run. If a run
stops before the peak, the script runs it again with more and larger increments (job name with `_X`).

**Runs:** no corrosion; $d/t$ = 0.5 with $L$ = 100, 200, 400 and 800 mm; $d/t$ = 0.25 and 0.75 with $L$ = 200 mm;
fine mesh for $d/t$ = 0.5, $L$ = 200 mm.

## 4. Results

### 4.1 Pressure curves

![Pressure curves](figures/chart_bp_curves.png)

Each curve rises steeply while the steel is elastic, bends over when the thin area yields, and then rises slowly with
strain hardening until the wall becomes thinner faster than the steel hardens. The highest point is the burst pressure.
Long and deep patches yield early and have a clear peak with a falling curve after it.

### 4.2 Burst pressure, Abaqus vs DNV

| Pipe | $d/t$ | $L$ (mm) | Abaqus (MPa) | DNV-RP-F101 (MPa) | Abaqus / DNV |
|---|---:|---:|---:|---:|---:|
| no corrosion | 0 | – | 29.17 \* | 27.23 | 1.07 |
| shallow patch | 0.25 | 200 | 27.64 \* | 23.92 | 1.16 |
| short patch | 0.50 | 100 | 26.63 | 23.11 | 1.15 |
| | 0.50 | 200 | 22.25 | 19.24 | 1.16 |
| | 0.50 | 400 | 18.61 | 16.40 | 1.13 |
| long patch | 0.50 | 800 | 16.74 | 14.94 | 1.12 |
| deep patch | 0.75 | 200 | 15.19 | 12.13 | 1.25 |

\* For these two pipes the solver stopped exactly on the flat top of the curve: the pressure stayed the same to 4
digits over the last 30 (no corrosion) and 150 (shallow patch) increments, and for the pipe without corrosion the
stiffness matrix had already turned negative (the sign that the top is reached). The value is the top of the curve.

### 4.3 Hand check for the pipe without corrosion

For a thin closed pipe with a power-law steel ($\sigma = K\varepsilon^n$) and the von Mises yield rule, the pressure is
highest when the hoop strain reaches $n/2$, which gives (Zhu & Leis, 2006):

$$P_b = \left(\frac{1}{\sqrt{3}}\right)^{n+1}\frac{4\,t}{D}\,\sigma_{uts} = \left(\frac{1}{\sqrt{3}}\right)^{1.0775}\frac{4 \times 12.7}{508}\times 531 = 29.4\ \text{MPa}$$

Abaqus gives 29.17 MPa, 0.7 % lower (the thick wall: the inner surface strains more than the middle of the wall).
So the model reproduces the theory for a plain pipe.

### 4.4 Mesh check

![Mesh check](figures/chart_bp_mesh.png)

For $d/t$ = 0.5, $L$ = 200 mm: normal mesh 22.25 MPa, fine mesh (3.4 times more elements, 12 through the wall)
22.04 MPa, a difference of −0.9 %. The two curves lie on top of each other up to the peak. The normal mesh is fine
enough.

## 5. What the results mean

1. **DNV-RP-F101 is on the safe side for every case**, by 12–16 % for most patches. The trends agree: the burst
   pressure falls with the patch length and levels off for long patches, and falls faster than linearly with the depth.
2. **Most of the gap is the yield rule, not the corrosion.** The model uses the von Mises rule, which for a closed pipe
   gives a burst pressure $2/\sqrt{3}$ = 1.155 times the Tresca value. Burst tests of real pipes usually lie between
   the Tresca and the von Mises values (Zhu & Leis, 2006). The DNV equation was calibrated against tests, so a
   von Mises model is expected to be about 5–15 % above it. The no-corrosion pipe (7 %) shows the part that is not
   caused by the patch.
3. **The deepest patch has the largest gap (25 %).** A likely reason: with only a quarter of the wall left, the
   full-thickness wall beside the 100 mm wide patch carries a larger share of the load. The DNV equation does not use
   the patch width, so it cannot include this help. (Not checked with a second patch width.)
4. **What the model does not include:** a fracture criterion (the model fails only by plastic collapse, which is right
   for tough modern line pipe steel), a rounded patch edge, residual stress and the weld seam.

## 6. Limits and open points

- The uniform strain 8 % is my pick for X65; a test certificate value would change the curve after yield a little.
- One patch width (100 mm) only.
- No burst test is reproduced here; a next step would be one published burst test of a corroded pipe with the measured
  steel curve.

## 7. Files

| File | What it is |
|---|---|
| `corroded_pipe_study.py` | writes the meshes and input files, runs Abaqus, reads the results (`abaqus python corroded_pipe_study.py`) |
| `run_L15_TEST.bat`, `run_L15_ALL.bat` | run one pipe / all pipes on a Windows laptop |
| `make_L15_charts.py` | the 3 charts from the CSV files (normal Python with pandas and matplotlib) |
| `results_burst/burst_results.csv` | one line per run: geometry, Abaqus and DNV burst pressure, ratio |
| `results_burst/<job>_curve.csv` | pressure vs outward movement of the inner wall at the patch centre, per increment |
| `figures/` | chart_bp_vs_dnv.png, chart_bp_curves.png, chart_bp_mesh.png |

## 8. What went wrong on the way

| Problem | Cause | Fix |
|---|---|---|
| The script stopped with `KeyError: 'Assembly ASSEMBLY'` when reading the results | the pressure factor was read from the `.odb` history with a wrong name | the pressure factor is read from the `.msg` file (line "CURRENT LOAD PROPORTIONALITY FACTOR") |
| 4 pipes had not reached the peak after 60 increments | the arc-length steps were too small for the long plastic part of the curve | automatic second run `_X` with 200 increments and larger steps |
| 2 pipes (no corrosion, $d/t$ 0.25) still "without a peak" | the solver reached the flat top and then took only tiny steps there | the flat top (same pressure to 4 digits over 30–150 increments) is the burst pressure; see Section 4.2 |
| The fine-mesh run was stopped by hand before its end | the laptop had to be closed | the script now counts a run as finished when its `.msg` file shows the pressure falling after the peak, so the run was not repeated |

Large Abaqus files (`.odb`, `.inp`, …) are not stored in this repository.

## 9. What AI did and what I did

The mesh generator, the input files, the DNV comparison, the hand check and the charts were written with an AI
assistant (Claude). I chose the case, ran every analysis on my laptop and checked the results.

## 10. References

- DNV, *DNV-RP-F101 Corroded pipelines*, Recommended Practice (Part B, capacity equation for a single defect under
  internal pressure). Cited only.
- X.-K. Zhu and B. N. Leis, "Average shear stress yield criterion and its application to plastic collapse analysis of
  pipelines", *International Journal of Pressure Vessels and Piping* 83 (2006) 663–671.
- API Specification 5L, *Line Pipe* (grade X65 minimum strengths).
