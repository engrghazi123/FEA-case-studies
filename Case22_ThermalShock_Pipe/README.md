# Case 22 – Thick-walled pipe under thermal shock: transient thermal stress verified against the exact solution

**Status (8 Dec 2026): done.** 3 runs (Abaqus/Standard, coupled temperature–displacement), exact solution in Python,
charts on the laptop.

**In one sentence:** A hot steel pipe at 300 °C is suddenly cooled to 20 °C on the inside; I computed the temperature
and the thermal stress through the wall in Abaqus and compared them with the exact solution. With small enough time
steps Abaqus is **within 0.7 % of the exact stress at every time**; with larger time steps the error grew to 5 % late
in the cooling – the **time step**, not the mesh, was the problem.

![Stress at the inside surface against time](figures/chart_S21_inside_stress.png)

![Temperature and hoop stress in the pipe wall after 10 s and 50 s](figures/pic_C22_rings_temperature_hoop.png)

*Run SHOCK_N60, the axisymmetric model shown as a full ring. After 10 s only a thin layer at the inside has cooled;
it wants to shrink, the hot wall behind it holds it, and the hoop stress at the inside is 722 MPa (tension), with
up to 254 MPa compression further out. After 50 s the cold layer is thicker and the inside hoop stress has dropped
to 364 MPa.*

Video, temperature and hoop stress in the wall from 0.1 s to 200 s: [`figures/video_thermal_shock.mp4`](figures/video_thermal_shock.mp4)
(17 s; colours from the exact solution, dots from Abaqus).

---

## 1. Why this problem

Thermal shock happens in power plant and process pipes when cold water hits a hot pipe (for example at start-up or
in an emergency cooling). The inside surface cools at once and tries to shrink, the hot wall behind it does not let
it, and a high tensile stress appears at the inside surface. This stress, repeated, causes thermal fatigue cracks.
Pressure vessel codes (ASME VIII-2, EN 13445-3) ask for a transient thermal and stress analysis. This case checks that
such an analysis gives the right numbers.

## 2. The problem (my picks for a hot feed-water pipe)

- Inside radius a = 150 mm, wall 40 mm (outside radius b = 190 mm), long pipe with free ends.
- Steel, constant properties: E = 200 GPa, ν = 0.3, α = 12.5 × 10⁻⁶ /K, conductivity 45 W/(m K),
  density 7 850 kg/m³, specific heat 480 J/(kg K) → thermal diffusivity κ = 11.9 mm²/s.
- The whole pipe is at 300 °C; at t = 0 the inside surface drops to 20 °C **at once** (the upper bound of a cold-water
  shock); the outside is insulated. Elastic steel, as in a code elastic stress analysis.
- The wall needs about $(b-a)^2/\kappa$ = 134 s to feel the shock; the runs go to 600 s.

**The limit at the first moment:** at the inside surface, just after the shock, the steel cannot shrink at all:

$$\sigma_{\text{hoop}} = \sigma_{\text{axial}} = \frac{E\,\alpha\,\Delta T}{1-\nu} = \frac{200\,000 \times 12.5\times10^{-6} \times 280}{0.7} = 1000 \text{ MPa}$$

## 3. The model and the exact solution

**Abaqus/Standard** (written by a Python script, no Abaqus/CAE): a thin axisymmetric strip of the wall (CAX4T, coupled
temperature–displacement), one element high, the bottom edge held axially and the top edge kept plane (a long pipe
with free ends). The radial mesh is finest at the inside surface:

| Run | Elements through the wall | First element at the inside | Largest time step |
|---|---:|---:|---|
| `SHOCK_N60` | 60 | 0.05 mm | 2 s (temperature change per step ≤ 50 K) |
| `SHOCK_N120` | 120 | 0.025 mm | 2 s (≤ 50 K) |
| `SHOCK_N120_DT` | 120 | 0.025 mm | **0.2 s (≤ 5 K)** |

**Exact solution** (`exact_thermal_shock.py`, independent of Abaqus):
- temperature in a hollow cylinder with the inside held at 20 °C and the outside insulated: a series of Bessel
  functions (Carslaw & Jaeger, 400 terms);
- stresses for that temperature in a long thick cylinder with free ends (Timoshenko & Goodier):

$$\sigma_\theta = \frac{E\alpha}{(1-\nu)\,r^2}\left[\frac{r^2+a^2}{b^2-a^2}\,I(b) + I(r) - \Delta T\,r^2\right], \qquad I(r) = \int_a^r \Delta T\, r\,dr$$

## 4. Results

Hoop stress at the inside surface:

| Time | Exact | 60 el., step ≤ 2 s | 120 el., step ≤ 2 s | 120 el., step ≤ 0.2 s |
|---:|---:|---:|---:|---:|
| 0.1 s | 972.7 MPa | 959.3 (−1.4 %) | 966.2 (−0.7 %) | 966.2 (**−0.7 %**) |
| 1 s | 913.1 MPa | 910.2 (−0.3 %) | 912.2 (−0.1 %) | 911.2 (**−0.2 %**) |
| 10 s | 719.3 MPa | 721.7 (+0.3 %) | 722.4 (+0.4 %) | 719.1 (**−0.0 %**) |
| 50 s | 360.4 MPa | 364.3 (+1.1 %) | 364.7 (+1.2 %) | 360.6 (**+0.0 %**) |
| 100 s | 156.2 MPa | 160.0 (+2.4 %) | 160.2 (+2.6 %) | 156.5 (**+0.2 %**) |
| 200 s | 29.4 MPa | 30.9 (+5.2 %) | 30.9 (+5.4 %) | 29.5 (**+0.4 %**) |

![Temperature and stress through the wall](figures/chart_S21_through_wall.png)

**What this shows:**

1. **The peak stress is close to 1000 MPa – far above the yield stress of the steel.** An elastic analysis shows that
   the inside surface yields in such a shock; a real design needs a plastic or fatigue (shakedown) check. The stress
   falls to half in about 30 s and to almost zero after 400 s.
2. **Early times are set by the mesh.** At 0.1 s the cold layer is only about 1 mm thick. The 60-element mesh is
   1.4 % low, the 120-element mesh 0.7 % low. The first element must be much thinner than the cold layer.
3. **Late times are set by the time step.** The two meshes with large time steps give the same late values, both
   2.4–5.4 % too high at 100–200 s. With 10 times smaller time steps the error drops to 0.2–0.4 %. A mesh study alone
   would have missed this.
4. **Through the wall Abaqus follows the exact curves everywhere** (chart above): tension at the inside, compression
   in the outer part of the wall, and the zero crossing moving outwards with time.

## 5. Checks

| Check | Result |
|---|---|
| Limit at t → 0 | $E\alpha\Delta T/(1-\nu)$ = 1000 MPa; exact series 972.7 MPa at 0.1 s, as expected just below the limit |
| Hoop = axial stress at the inside surface | yes in all runs (966.2 / 966.3 MPa at 0.1 s) – the long-pipe condition works |
| Radial stress at the free inside surface | 0.08–0.16 MPa (should be 0) |
| Mesh (60 → 120 elements) | 0.7 % at 0.1 s, at most 0.2 % after 1 s |
| Time step (≤ 2 s → ≤ 0.2 s) | 1.1–4.7 % at 50–200 s |
| End state (600 s) | uniform 20 °C, stresses zero |

## 6. What went wrong on the way

| Problem | Cause | Fix |
|---|---|---|
| The results reader stopped on the server | the list of output frames was sliced (`frames[1:]`), which the Abaqus Python odb object does not allow | frames read one by one by index; read errors now written to the run log |
| FE 2–5 % too high late in the cooling | time steps up to 2 s | third run with steps ≤ 0.2 s (and ≤ 5 K per step) |

## 7. Limits

- The inside surface is cooled at once (infinite heat transfer); real water cooling is slower and the stress lower.
- Constant steel properties; real conductivity, expansion and modulus change between 20 and 300 °C.
- Elastic steel; no pressure; no axial restraint from the piping system.

## 8. Files

| File | What it does |
|---|---|
| `thermal_shock_pipe.py` | writes and runs the 3 Abaqus jobs and writes temperature and stresses through the wall at 13 times |
| `exact_thermal_shock.py` | the exact solution → `results_shock/exact_fields.csv` (numpy, scipy) |
| `run_S21_ALL.bat` | runs the jobs on Windows (1 core, about 2.5 minutes for all three) |
| `post/make_S21_charts.py` | draws the two charts in `figures/` |
| `post/make_S21_video.py` | makes the video in `figures/` from the exact solution and the Abaqus results (needs ffmpeg) |

```
abaqus python thermal_shock_pipe.py
python exact_thermal_shock.py
python post/make_S21_charts.py
python post/make_S21_video.py
```

## 9. What AI did and what I did

The input generator, the exact solution, the run scripts and the charts were written with an AI assistant (Claude).
I chose the checks, ran every analysis and compared every number.

## 10. References

1. Carslaw, H. S. and Jaeger, J. C., *Conduction of Heat in Solids*, 2nd ed., Oxford, 1959, Ch. 13 (hollow cylinder).
2. Timoshenko, S. P. and Goodier, J. N., *Theory of Elasticity*, 3rd ed., McGraw-Hill, 1970, Sec. 151 (thermal stresses
   in a long cylinder).
3. ASME BPVC Section VIII Division 2 and EN 13445-3 (transient thermal stress analysis of pressure parts) – cited only.

*Author: Amer Riaz Ghazi – mechanical engineer, PhD researcher in nonlinear finite element simulation.*
