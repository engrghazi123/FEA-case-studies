# Case 19 – IEA 15 MW tower and monopile: soil–structure interaction and natural frequency (p-y springs)

**Status (8 Dec 2026): done.** 7 frequency runs (Abaqus/Standard), a beam check in Python, charts on the laptop.

**In one sentence:** In [Case 03](../Case03_IEA15MW_Tower/) the IEA 15 MW tower and monopile, clamped at the seabed,
gave a first natural frequency of 0.179 Hz, while the NREL report gives 0.170 Hz; here I added the soil in two ways.
Soil springs from the NREL report change almost nothing (0.1789 Hz); a pile in the soil with DNV p-y springs lowers the
frequency by **10–12 %** to **0.158–0.162 Hz**. The report value lies between the two, and the water around the
monopile changes the frequency by less than 1 %.

![First natural frequency for each foundation model](figures/chart_S20_soil_frequency.png)

---

## 1. Why this problem

The first natural frequency of an offshore wind turbine must stay between the rotor speed (1P) and the blade passing
speed (3P), with a margin. The soil is the most uncertain part of the structure: a softer soil lowers the frequency.
Designers therefore check the frequency with several soil models. This case does that for the public IEA 15 MW
reference turbine.

## 2. The model (Abaqus/Standard, written by a Python script, no Abaqus/CAE)

The same shell model as Case 03 step 4: tower and monopile from the IEA 15 MW data (diameters and wall thicknesses),
S4R shells (element size 0.172 $\sqrt{Rt}$ along and 0.344 $\sqrt{Rt}$ around, × 0.5), steel E = 200 GPa with
7 % extra mass for outfitting, rotor and nacelle as one mass of 1 017 t with its inertia at the top, transition piece
100 t. Water depth 30 m. Frequency step, 10 modes.

![The tower and the three foundation models](figures/chart_S20_model_sketch.png)

**Foundations:**

| Run | Foundation |
|---|---|
| `SOIL_CLAMP` | clamped at the seabed (z = −30 m): repeats Case 03 |
| `SOIL_NREL` | springs at the seabed from the NREL report (Appendix B.2): sideways, rocking, vertical, twisting, from G = 140 MPa, ν = 0.4, pile radius 5 m, 45 m in the soil |
| `SOIL_PY35`, `_PY38`, `_PY40` | the pile in the soil down to its tip (z = −75 m, wall 55.3 mm), with springs on every ring of nodes: the starting slope of the DNV-RP-C212 / API p-y curve for sand, $E_{py} = k\,X$, $k = 226 - 20.6\varphi + 0.423\varphi^2$ (MPa/m) = 23.2 / 54.0 / 78.8 MPa/m for a friction angle φ of 35° / 38° / 40° (dense sand, my pick: the report gives no friction angle) |
| `SOIL_CLAMP_WATER`, `SOIL_PY38_WATER` | as above + the water moving with the monopile below the sea surface: added mass outside (C<sub>a</sub> = 1) and the water inside the pile (an upper bound) |

**Independent check:** `beam_soil_check.py` – a beam model in Python (numpy) of the same tower, monopile, masses and
foundations.

## 3. Results

| Run | Shell model f1 | Beam check f1 | Shell / beam | Against the NREL report (0.170 Hz) |
|---|---:|---:|---:|---:|
| Clamped | 0.1792 Hz | 0.1799 Hz | −0.4 % | +5.4 % |
| NREL report springs | 0.1789 Hz | 0.1796 Hz | −0.4 % | +5.3 % |
| p-y springs, φ 35° | 0.1580 Hz | 0.1599 Hz | −1.2 % | −7.1 % |
| p-y springs, φ 38° | 0.1607 Hz | 0.1629 Hz | −1.3 % | −5.5 % |
| p-y springs, φ 40° | 0.1618 Hz | 0.1641 Hz | −1.4 % | −4.9 % |
| Clamped + water | 0.1790 Hz | 0.1798 Hz | −0.4 % | +5.3 % |
| p-y φ 38° + water | 0.1598 Hz | 0.1625 Hz | −1.7 % | −6.0 % |

**What this shows:**

1. **The soil model matters more than anything else here.** Springs only at the seabed (NREL report values) behave
   almost like a clamp (−0.2 %). A pile that bends in the soil lowers the frequency by 10–12 %: the pile can bend and
   tilt below the seabed, which a clamp or seabed springs do not allow.
2. **The NREL report value (0.170 Hz) lies between the two models:** 5–7 % above the p-y models and 5 % below the
   clamped model. Without the report's own soil model I cannot say which one is closer to it; the spread itself is
   the point: the soil assumption moves the frequency by ±5 %.
3. **The friction angle matters less:** from 35° to 40° the frequency rises by only 2.4 %, although the soil
   stiffness is 3.4 times larger.
4. **The water changes the frequency by 0.1 % (clamped) and 0.6 % (p-y)**, even as an upper bound. In the first
   bending mode the bottom of the structure hardly moves; the heavy rotor and nacelle at the top dominate.
![First mode shape along the tower and monopile](figures/chart_S20_mode_shapes.png)

**The mode shape shows why** (chart above, read from the Abaqus results): with the seabed springs of the report the
monopile hardly moves at the seabed (0.01 % of the tower-top movement) – it behaves like a clamp. With the p-y springs
the pile moves 0.8–1.3 % of the top movement at the seabed and bends in the soil down to about 20–30 m below the
seabed; at the sea surface it moves about twice as much as with the seabed springs. This extra flexibility at the
bottom is what lowers the frequency.

Video, both towers swaying at their own frequency (seabed springs next to the pile with p-y springs, φ 38°):
[`figures/video_sway_two_soils.mp4`](figures/video_sway_two_soils.mp4) (18 s, 3 × faster than real time; the size of the sway is
chosen and drawn much larger than in reality).

5. **The shell model and the beam check agree within 0.4–1.7 %.** The shell model is always a little lower,
   probably because the thin shell cross-sections can ovalize a little, which a beam cannot.

## 4. Checks

| Check | Result |
|---|---|
| `SOIL_CLAMP` against Case 03 step 4 | 0.1792 Hz, the same as Case 03 |
| Shell model against the beam check, all 7 runs | −0.4 % to −1.7 % |
| First mode is a bending mode | yes: the effective mass in the bending direction is 1 702 t (clamped + water), almost zero in the other direction |
| Second mode | the same bending in the other direction, 0.7–1.0 % higher (the rotor and nacelle inertia is not the same about the two axes) |

## 5. What went wrong on the way

| Problem | Cause | Fix |
|---|---|---|
| Both water runs stopped in the input check | I wrote the units of the added mass as `MASS PER UNIT AREA`; Abaqus wants `UNITS=MASS PER AREA` | text corrected, the two runs repeated |
| First run did not start on the server | the start file passed the Abaqus command with quotes, and the script added its own quotes | the script removes the quotes first |

## 6. Limits

- Only the starting (small-strain) stiffness of the p-y curves; real soil softens with the load and with cycles.
- One soil layer (sand) with one friction angle along the whole pile; no scour.
- The NREL report springs are used as given; the report's own soil model was not rebuilt.
- No rotor aerodynamics or damping: these are the structural frequencies only.

## 7. Files

| File | What it does |
|---|---|
| `iea15mw_soil_frequency.py` | writes and runs the 7 Abaqus frequency runs and reads the frequencies (`SOIL_ONLY` selects runs) |
| `beam_soil_check.py` | the beam check → `results_soil/beam_frequencies.csv` |
| `data/` | tower and monopile geometry of the IEA 15 MW turbine |
| `run_S20_TEST.bat`, `run_S20_A.bat`, `run_S20_B.bat`, `run_S20_ALL.bat` | run the jobs on Windows (2 chains × 4 cores) |
| `post/make_S20_charts.py` | draws the frequency chart in `figures/` |
| `read_mode_shapes.py`, `run_mode_shapes_S20.bat` | read mode 1 along one line of nodes from the `.odb` files → `results_soil/mode1_shape_<job>.csv` (no new analysis) |
| `post/make_S20_mode_chart.py` | draws the mode shape chart in `figures/` |
| `post/make_S20_sway.py` | draws the model sketch and the sway video in `figures/` (needs ffmpeg) |

```
abaqus python iea15mw_soil_frequency.py
python beam_soil_check.py
python post/make_S20_charts.py
abaqus python read_mode_shapes.py
python post/make_S20_mode_chart.py
python post/make_S20_sway.py
```

## 8. What AI did and what I did

The input generator, the beam check, the run scripts and the chart were written with an AI assistant (Claude).
I chose the soil models and the checks, ran every analysis and compared every number.

## 9. References

1. Gaertner, E. et al., *Definition of the IEA 15-Megawatt Offshore Reference Wind Turbine*, NREL/TP-5000-75698, 2020
   (geometry, masses, natural frequency, Appendix B.2 soil springs).
2. DNVGL-RP-C212, *Offshore soil mechanics and geotechnical engineering*, App. B.1.3 (p-y curves for sand; the same
   as API RP 2GEO).
3. Case 03 of this repository (the clamped shell model).

The DNV documents are only cited; no text or figures from them are reproduced here.

*Author: Amer Riaz Ghazi – mechanical engineer, PhD researcher in nonlinear finite element simulation.*
