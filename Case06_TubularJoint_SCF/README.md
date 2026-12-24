# Case 06 – Offshore tubular T-joint: hot-spot stress concentration factors vs. Efthymiou (DNV-RP-C203)

> **Correction, 24 December 2026.** All models in this case (shell and solid) have the chord wall **cut open under the
> brace**. In a normal tubular joint the chord wall runs through. This was found while rebuilding the joint in ANSYS
> ([Case 06b](../Case06b_TJoint_ANSYS_Solid/)). For the solid models under axial load, with the wall intact:
> - brace saddle: 0.98–1.42 × the equation, instead of 1.36–2.10;
> - chord crown: 0.92–1.06, instead of 0.53–0.88;
> - brace crown: 0.60–0.72, instead of 0.93–1.44;
> - chord saddle: 0.88–1.00, instead of 0.77–1.07.
>
> The shell models and the bending load cases have **not** been run again, so their numbers below are for a joint with this
> opening. The text and numbers below are the original ones; points that the correction changes are marked.

**Question:** a brace (small tube) is welded onto a chord (main tube) at 90°, as in an offshore jacket or a
foundation. When the brace is pulled, how much higher is the stress at the weld than the nominal stress in the
brace? This ratio, the **stress concentration factor (SCF)**, is what goes into the fatigue check of the joint
(hot-spot stress × S-N curve, DNV-RP-C203).

**Check:** the parametric equations of Efthymiou, as given in DNV-RP-C203 (Appendix B, Table B-1, T/Y joint,
axial load, chord ends fixed).

**Answer (9 joint shapes × 3 load types, chord side):**
- pull on the brace (axial), chord saddle: FE / equation = **1.07** on average (0.96–1.21);
- in-plane bending, chord crown: **1.00** (0.73–1.33);
- out-of-plane bending, chord saddle: **0.80** (0.63–1.03) – here the equation gives more than the FE.

The brace side comes out much too high in a shell model (2.0–2.7 × the equations on average, 1.3–3.1 for single values). A **solid model with the weld**
(Section 7) brings the brace crown to **0.93–0.95** (J1, J2) and the brace saddle from 2.6–2.8 down to **1.36–2.10**.

![FE against Efthymiou](figures/chart_tjoint_scf_vs_efthymiou.png)

## 1. Model

| Item | Value |
|---|---|
| Chord | outer diameter D = 1000 mm, wall T = D/(2γ), length L = 8 D (α = 2L/D = 16, so the short-chord factor is 1) |
| Brace | outer diameter d = βD, wall t = τT, length 3 d above the chord |
| Elements | S4R shells on the mid-surfaces, weld not modelled; fine mesh at the intersection (min(t, T)/3), coarser away from it |
| Chord wall under the brace | cut open (**not** as in a normal joint, see the correction at the top) |
| Supports | both chord ends fully fixed ("chord ends fixed" case of the equations) |
| Loads | (1) axial pull on the brace end, (2) in-plane bending moment, (3) out-of-plane bending moment – each through a kinematic coupling at the brace end, sized to give a nominal brace stress of 100 MPa (axial: P/A; bending: M/Z, Z = brace section modulus) |
| Steel | linear elastic, E = 210 GPa, ν = 0.3 |
| Analysis | linear static (Abaqus 2024) – runs on a linear-only licence |
| Joints | β = 0.4–0.8, γ = 12–24, τ = 0.5–1.0 (9 shapes, all inside the validity range of the equations) |

Built-in checks in every run: every face of the geometry must get elements, both chord ends and the brace end
must be supported, and the support reactions must add up to the applied force (axial: equal and opposite to all printed
digits; bending: below 0.01 N, as they should be for a pure moment).

## 2. How the hot-spot stress is found

![Hot-spot method](figures/chart_tjoint_hotspot_method.png)

The stress on the outer surface is read along four lines (chord saddle, chord crown, brace saddle, brace crown).
The hot-spot stress is the straight line through two read-out points, extended back to the weld toe
(DNV-RP-C203 Section 4.2):

$$a = 0.2\sqrt{r\,t}, \qquad b_{\text{brace}} = 0.65\sqrt{r\,t}, \qquad b_{\text{chord crown}} = 0.4\,(r\,t\,R\,T)^{1/4}, \qquad b_{\text{chord saddle}} = \frac{\pi R}{36}\ (5^\circ)$$

$$\sigma_{\text{hot spot}} = \sigma_a + (\sigma_a - \sigma_b)\,\frac{a}{b-a}, \qquad \text{SCF} = \frac{\sigma_{\text{hot spot}}}{\sigma_{\text{nominal}}}$$

(r, t = brace radius and wall; R, T = chord radius and wall; mid-surface radii used.)

A shell model has no weld, so the "weld toe" must be chosen. The chart uses the line where the two shell
mid-surfaces meet (IIW advice for shell models without a weld). `hotspot.py` also reports a second choice – the
toe on the chord's outer surface – which gives a chord saddle FE/Efthymiou of 0.88 on average (0.81–0.95).

## 3. Results – axial load (normal mesh)

| Joint | β | γ | τ | Elements | Chord saddle: Efthymiou | Chord saddle: FE | FE / Eft. | Chord crown: Eft. / FE | Brace saddle: Eft. / FE | Brace crown: Eft. / FE |
|---|---|---|---|---|---|---|---|---|---|---|
| J1 | 0.40 | 12 | 0.50 | 47,168 | 5.97 | 6.28 | 1.05 | 2.63 / 3.33 | 6.19 / 16.29 | 2.71 / 6.24 |
| J2 | 0.60 | 12 | 0.50 | 58,802 | 6.11 | 6.74 | 1.10 | 2.49 / 2.02 | 6.20 / 16.87 | 2.52 / 5.08 |
| J3 | 0.80 | 12 | 0.50 | 74,057 | 4.90 | 5.39 | 1.10 | 2.67 / 1.35 | 5.09 / 12.81 | 2.51 / 4.61 |
| J4 | 0.60 | 20 | 0.50 | 160,289 | 10.18 | 10.18 | 1.00 | 2.72 / 2.01 | 9.46 / 28.99 | 2.02 / 5.01 |
| J5 | 0.60 | 24 | 0.50 | 227,429 | 12.21 | 11.76 | 0.96 | 2.81 / 2.00 | 11.10 / 34.58 | 1.75 / 4.96 |
| J6 | 0.60 | 12 | 1.00 | 15,029 | 13.09 | 15.79 | 1.21 | 4.98 / 4.74 | 8.32 / 15.65 | 2.65 / 3.66 |
| J7 | 0.40 | 20 | 0.70 | 67,271 | 14.41 | 14.55 | 1.01 | 4.05 / 3.60 | 11.00 / 28.34 | 2.42 / 5.33 |
| J8 | 0.80 | 20 | 0.70 | 104,100 | 11.82 | 13.23 | 1.12 | 4.08 / 2.22 | 8.83 / 24.97 | 2.02 / 4.18 |
| J9 | 0.60 | 16 | 0.70 | 53,379 | 11.79 | 12.25 | 1.04 | 3.67 / 2.69 | 9.08 / 23.64 | 2.33 / 4.46 |

FE = hot-spot SCF with the toe on the shell line (choice A). Full numbers: `results_tjoint/hotspot_scf.csv`.

## 4. Results – bending of the brace (normal mesh)

The Efthymiou equations for bending (DNV-RP-C203 Table B-1, eqs 8–11) give the chord crown and brace crown for
in-plane bending, and the chord saddle and brace saddle for out-of-plane bending. Under bending one side of the
joint is pulled and the other pushed, so each side is extrapolated separately and the larger hot spot is used.

| Joint | IPB chord crown: Eft. / FE | IPB brace crown: Eft. / FE | OPB chord saddle: Eft. / FE | OPB brace saddle: Eft. / FE |
|---|---|---|---|---|
| J1 | 1.96 / 2.61 | 2.38 / 5.84 | 3.92 / 3.12 | 4.05 / 10.99 |
| J2 | 2.10 / 2.35 | 2.41 / 5.33 | 5.30 / 3.79 | 4.89 / 13.27 |
| J3 | 2.00 / 1.85 | 2.28 / 4.66 | 5.58 / 3.49 | 4.63 / 12.14 |
| J4 | 2.84 / 2.85 | 2.94 / 6.51 | 8.84 / 6.14 | 7.95 / 22.37 |
| J5 | 3.17 / 3.06 | 3.17 / 7.04 | 10.61 / 7.23 | 9.45 / 26.72 |
| J6 | 3.79 / 4.22 | 2.86 / 3.82 | 10.61 / 10.95 | 6.73 / 11.38 |
| J7 | 3.79 / 3.74 | 3.35 / 6.83 | 9.14 / 8.80 | 7.67 / 17.40 |
| J8 | 3.36 / 2.46 | 2.87 / 4.82 | 13.02 / 10.99 | 8.79 / 21.80 |
| J9 | 3.32 / 2.87 | 2.93 / 5.35 | 9.90 / 8.71 | 7.51 / 17.49 |

Full numbers: `results_tjoint_IPB/hotspot_scf.csv`, `results_tjoint_OPB/hotspot_scf.csv`.

## 5. Mesh check

Four joints (J2, J4, J6, J8) were run again with elements **half as big** (up to 781,174 elements). The hot-spot
SCFs change by **at most 1.3 %**, the chord saddle by **at most 0.3 %** (`mesh_check_summary.txt`).
For out-of-plane bending, J2 and J8 were run again in the same way: the chord saddle changes by −0.3 % and −0.6 %
(`results_tjoint_OPB_fine2`). So the differences to the equations are not a mesh effect.

## 6. What the results mean

1. **Chord saddle under axial load: good agreement.** FE/Efthymiou = 1.07 on average (0.96–1.21). The equations are curve fits
   to older FE and test data, so differences of this size are normal. The largest difference (+21 %) is for the
   joint with τ = 1 (brace wall as thick as the chord wall).
2. **Chord crown: the FE gives less than the equations** (0.79 on average). The equation for the crown includes a
   term for bending of the whole chord; with both chord ends fixed and a long chord, this bending is small in the
   model, so the equation is on the safe side here.
   *Corrected 24 Dec 2026: in the solid models the low value came from the opening in the chord wall (Case 06b).*
3. **In-plane bending, chord crown: very good agreement** – 1.00 on average.
4. **Out-of-plane bending, chord saddle: the FE gives about 20 % less than the equation** (0.80 on average; mesh
   checked). The equations are curve fits meant for design; for these joints the out-of-plane equation is on the
   safe side. The largest gap (0.63) is for the widest brace (β = 0.8, γ = 12).
5. **Brace side: the shell model is not good enough.** The FE values are 1.3–3.1 × the equations (about 1.3–1.6 × on average with
   the toe on the chord's outer surface). In a shell model the brace is joined to the middle of the chord wall and
   there is no weld to spread the load, so the stress at the brace side of the junction is overestimated.
   For the brace side, a solid model with the weld is the right tool (Section 7).
   *Corrected 24 Dec 2026: the opening in the chord wall also raises the brace saddle stress. How much in the shell models
   is not checked.*

## 7. Solid model with the weld (joints J1, J2, J8, axial load)

DNV-RP-C203 says the weld should be in the model when the brace side is checked. So three joints were built
again as **solids with the weld**:

- **Mesh:** quadratic tetrahedra (C3D10), a quarter model with symmetry on the two planes through the joint, and
  elements of about $t/3$ (5.8–6.9 mm) along the four read-out lines.
- **Weld:** a concave fillet of radius $t$ (brace wall thickness) along the outer brace–chord intersection.
- **Weld toe:** found on the surface by the script, as the first point on the plain tube. It came out at the
  fillet radius at the crowns (17.5 or 20.8 mm from the intersection line) and at 4.5–13 mm at the saddles, where
  the fillet sits in a wider angle.
- **Read-out points:** the same as in Section 2, measured from the weld toe, outer surface, maximum principal stress.

![Shell against solid](figures/chart_tjoint_shell_vs_solid.png)

| Solid model with the weld, J2 (quarter model shown mirrored) | Close-up at the brace saddle |
|---|---|
| ![J2 solid model](figures/pic_C06_J2_whole_maxp.png) | ![J2 saddle](figures/pic_C06_J2_saddle_maxp.png) |

*Brace pulled with 100 MPa nominal stress; largest principal stress (MPa, colour scale 0–1000, values above 1000 in
red). The highest value, about 1500–1600 MPa, is in the weld at the brace saddle (1502 MPa at the element points,
1601 MPa after averaging to the nodes). This local peak is higher than the hot-spot stress: the hot-spot method reads
the stress a little away from the weld and extends it back to the weld toe, which gives SCF 10.1 at the brace saddle
(about 1010 MPa).*

| Joint | Chord saddle | Chord crown | Brace saddle | Brace crown | Weld leg at the saddle | Elements (quarter) |
|---|---|---|---|---|---|---|
| J1 (β 0.4) | 0.77 | 0.88 | 1.36 | 0.95 | 13.1 mm | 114 834 |
| J2 (β 0.6) | 0.90 | 0.65 | 1.63 | 0.93 | 10.1 mm | 576 293 |
| J8 (β 0.8, τ 0.7) | 1.07 | 0.53 | 2.10 | 1.44 | 4.5 mm | 635 861 |
| J2, weld radius 1.5 t | 0.83 | 0.64 | 1.47 | 0.87 | 14.9 mm | 575 631 |

The values in the table are FE / Efthymiou. The full numbers are in `results_tjoint_solid/shell_vs_solid.csv`,
`results_tjoint_solid/tjs_summary.csv` and `results_tjoint_solid_weld1.5/`.

**What it shows**

1. **The weld matters most on the brace side.** The brace crown goes from about 2 × the equation (shell) to
   0.93–0.95 (J1, J2). The brace saddle goes from 2.6–2.8 to 1.36–2.10.
2. **The brace saddle is still too high, and it grows as the weld at the saddle gets smaller.**
   - The values are 1.36 with a 13 mm weld leg, 1.63 with 10 mm and 2.10 with 4.5 mm.
   - A fillet with one radius cannot follow a real weld, which is usually built up at the saddle. Where the brace
     meets the chord at a wide angle, the fillet becomes very small.
   - A 1.5 × bigger fillet on J2 lowers the brace saddle from 1.63 to 1.47. So the weld size explains **part** of
     the difference, but not all of it. A weld profile that follows a real weld procedure (for example AWS D1.1)
     would be the next step.
   - *Corrected 24 Dec 2026: the main cause is the opening in the chord wall, not the weld size. With the wall intact and the
     same fillet the brace saddle is 0.98, 1.09 and 1.42 for J1, J2 and J8 (Case 06b).*
3. **The chord side stays close to the equations.** The chord saddle gives 0.77–1.07. The chord crown is below the
   equation, because the stress there is mostly bending of the whole chord. The equation is on the safe side there.
   *Corrected 24 Dec 2026: the low chord crown came from the opening; with the wall intact it is 0.92–1.06.*
4. **Limits.**
   - Abaqus flags about 8 % of the tetrahedra as distorted, which is normal next to a curved fillet. The stress
     lines are smooth, but no finer-mesh run was done, because J2 already has 576 000 elements in a quarter model.
   - J8 also has a different wall-thickness ratio (τ = 0.7), so it differs from J1 and J2 in more than β.

**How it was made:** the solid script went through several test runs before these results.

1. The first full model had 1.2 million elements. A second test still had 940 000 elements, which led to the
   quarter model.
2. The first read-out picked up nodes from inside the steel on the symmetry planes.
3. The next one found the weld toe up to 4.6 mm too early, on the fillet.

Each of these was found by checking the stress lines and the toe positions against the geometry, and fixed before
using any number. The old results are kept in `_archive`.

## 8. Files

| File | What it is |
|---|---|
| `tjoint_scf.py` | builds, runs and post-processes all joints (Abaqus/CAE noGUI) |
| `run_tjoint_TEST_laptop.bat`, `run_tjoint_ALL_laptop.bat` | one test joint / all 9 joints |
| `run_tjoint_BENDING_laptop.bat` | all 9 joints under in-plane and out-of-plane bending (TJ_LOAD = IPB / OPB) |
| `run_tjoint_MESHCHECK_server.bat`, `run_tjoint_OPB_MESHCHECK_laptop.bat` | the mesh checks (TJ_REFINE = 2) |
| `hotspot.py` | hot-spot extrapolation and comparison with Efthymiou (plain Python + numpy) |
| `make_tjoint_charts.py` | the two charts |
| `results_tjoint/` | `tjoint_summary.csv`, `tjoint_paths.csv`, `hotspot_scf.csv`, `run_log.txt` |
| `results_tjoint_IPB/`, `results_tjoint_OPB/` | the same for bending |
| `results_tjoint_fine2/`, `results_tjoint_OPB_fine2/` | the mesh checks |
| `tjoint_solid.py` | solid model with the weld (Section 7): quarter model, C3D10, weld toe and hot spot read-out (TJS_RUNS, TJS_WELD) |
| `run_tjoint_solid_TEST_laptop.bat`, `run_tjoint_solid_laptop.bat`, `run_tjoint_solid_FOLLOWUP_laptop.bat` | solid model: mesh test, J2, J1 + J8 + the weld-size check |
| `make_tjoint_solid_chart.py` | the shell-against-solid chart |
| `results_tjoint_solid/`, `results_tjoint_solid_weld1.5/` | solid results |

## 9. How I worked

The Python scripts were written with an AI assistant (Claude). I chose the case and the checks, ran every
analysis, looked at every result, and compared every number with the equations. The first two test runs were wrong
(first no mesh at all, then one chord end silently not meshed); the checks listed in Section 1 were added because of that.

## References

- DNV-RP-C203 *Fatigue design of offshore steel structures* (October 2011 edition used here): Appendix B,
  Table B-1 (Efthymiou equations) and Section 4.2 (hot-spot stress in tubular joints). Newer editions exist.
- P. Efthymiou (1988), *Development of SCF formulae and generalised influence functions for use in fatigue
  analysis*, OTJ 88, Surrey, UK.
- IIW recommendations for fatigue design of welded joints (hot-spot stress, shell models without weld).
