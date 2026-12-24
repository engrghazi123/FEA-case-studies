# Case 05 – Bolted L-flange of a wind turbine tower: bolt load transfer and bolt fatigue (EN 1993-1-9)

> **Update, 24 Dec 2026.** [Case 05b](../Case05b_BoltedFlange_ANSYS/) repeats this flange in ANSYS with a solid bolt. The bolt force agrees
> within 2 %. The fatigue lives below use the axial bolt stress only. With the bolt bending included they are about 3 to 5 times shorter
> for wall forces of 800 to 1200 kN, and the "no damage" wall force is lower.

**Question.** A wind-turbine tower or monopile is joined by a ring flange with many preloaded bolts.
When the wall pulls on the flange, how much of that pull goes into the bolt?
This decides the bolt's fatigue life.

**Answer in one line.** In a perfect flange (no gaps), the bolt feels much less extra force than the
classic hand method (Schmidt–Neuper) predicts. Before the flange opens it is about **2.8 %** of the wall force, against **17 %** in the hand method.
At the highest load, Z = 1500 kN, the FE bolt force is **19 % lower**.

![Load transfer function](figures/chart_flange_ltf.png)

| Perfect flange, wall pulled (Z = 1500 kN) | 2 mm gap open at the shell side, same load |
|---|---|
| ![Flange under tension](figures/pic_C05_tension_flange_mises.png) | ![Flange with a 2 mm gap](figures/pic_C05_gap_out_2mm_flange_mises.png) |

*Von Mises stress (MPa, colour scale 0–400), movement enlarged 30 times. Under tension the flanges open on the shell
side and stay pressed together at the inner edge (prying): the flange pivots about that edge, so the bolt is pulled and
bent. The bolt (a beam in the model, inside the flange) is red because its stress is above the scale: 929 MPa at the
highest load (pull + bending), 518 MPa from the preload alone (1680 kN / 3217 mm² = 522 MPa by hand).*

## 1. Model

One bolt segment (360°/140) of an L-flange is modelled in Abaqus/Standard.

| Item | Value | Source |
|---|---|---|
| Shell outer radius / wall | 3000 mm / 80 mm | Madsen et al. (2017) |
| Flange thickness | 180 mm | Madsen et al. (2017) |
| a (bolt to flange edge) / b (bolt to wall) | 150 mm / 120 mm | Madsen et al. (2017) |
| Bolt circle radius / number of bolts | 2840 mm / 140 | Madsen et al. (2017) |
| Bolt | M64, preload $F_V$ = 1680 kN | Madsen et al. (2017) |
| Hole diameter | 67 mm | **assumed** |
| Washer | Ø115 mm, 10 mm | assumed |
| Shell length above / below the flange | 800 mm | **assumed** |
| Steel | E = 210 GPa, ν = 0.3, **elastic** | – |
| Friction coefficient | 0.2 | assumed |

- Flanges and shells: C3D8I solid elements on a cylindrical grid, with the bolt hole cut out.
- Bolt: a B31 beam with the shank area, joined to the washer faces by distributing couplings.
- Contact between the two flange faces: hard normal contact with friction (surface to surface).
- Steps:
  1. Preload with `*Pre-tension Section`.
  2. Lock the bolt length.
  3. Apply pressure on the top of the upper shell. This gives the wall force Z per segment, in tension (to +1500 kN) or compression (to −1000 kN).
- Cut faces: symmetry in the hoop direction. Bottom shell end: fixed.

## 2. Hand method (Schmidt–Neuper)

$$p = \frac{C_S}{C} = 0.17,\qquad q = \frac{C_D}{C} = 0.83,\qquad
\lambda^* = \frac{0.7a + b}{0.7a} = \frac{0.7\cdot150+120}{0.7\cdot150} = 2.143$$

$$Z_I = \frac{a - 0.5b}{a + b}\,F_V = \frac{150-60}{270}\cdot1680 = 560\ \text{kN},\qquad
Z_{II} = \frac{F_V}{\lambda^* q} = \frac{1680}{2.143\cdot0.83} = 944.6\ \text{kN}$$

The bolt force $F_S$ has three straight parts:

$$F_S = \begin{cases} F_V + p\,Z & Z \le Z_I \\ \text{straight line between } (Z_I,\,1775.2) \text{ and } (Z_{II},\,2024.1) & Z_I < Z \le Z_{II} \\ \lambda^* Z & Z > Z_{II}\end{cases}$$

The values p = 0.17 and q = 0.83 are taken from the paper (Madsen et al., 2017, Table 6).
The paper gives $Z_I$ = 568 kN and $Z_{II}$ = 954 kN. The small difference comes from rounding λ* to 2.1 in the paper.

## 3. Results

| Wall force Z (kN) | Schmidt–Neuper (kN) | Abaqus, normal mesh (kN) | Abaqus, fine mesh (kN) |
|---|---|---|---|
| −1000 | 1510.0 | 1652.1 | 1652.2 |
| 300 | 1731.0 | 1689.7 | 1689.5 |
| 560 ($Z_I$) | 1775.2 | 1711.4 | 1710.7 |
| 944.6 ($Z_{II}$) | 2024.1 | 1883.8 | 1880.4 |
| 1200 | 2571.4 | 2163.5 | 2165.4 |
| 1500 | 3214.3 | 2592.8 | 2598.0 |

The full table is in `results_flange/schmidt_neuper.csv`.

**What the results show**

- **Mesh.** The fine mesh changes the bolt force by at most 0.2 % in tension and 0.01 % in compression, so the mesh is converged.
- **Closed flange.** The slope is about 0.028: the bolt takes only about 3 % of the wall force. The hand method uses p = 0.17, which is too high for a perfect, fully closed flange.
- **Opening.** The FE curve bends up smoothly from about Z ≈ 700 kN, as the flange starts to open at its outer edge. The hand method has sharp corners instead.
- **Prying.** After opening, the FE bolt force rises with a slope of about 1.4, lower than λ* = 2.14. At 1500 kN the FE force is 19 % below the hand method. Madsen et al. also found the numerical curve "significantly lower" than Schmidt–Neuper for a perfect flange.
- **Compression.** The bolt force drops only a little, from 1680 to 1652 kN at −1000 kN. The hand method extends the line $F_V + pZ$ into compression and gives 1510 kN. In reality, compression goes mostly through the contact faces, so the FE result is the more physical one.

**Limits (be careful)**

- The flange is perfect: no gaps and no tilt. Real flanges have gaps; section 4 shows what a tapered gap does.
- The steel is elastic, with no bolt or flange yielding.
- The hole and shell length are assumed. The bolt is a beam, so there is no thread or local bolt bending stress.
- This is a load transfer study, not a fatigue check.

## 4. Follow-up: a flange that is not flat (tapered gap)

Real flanges are not perfectly flat. Before the bolts are tightened there is often a small wedge-shaped gap.
In the model, the upper flange and shell are lifted by $g(r)$, straight in the radius: 0 at one edge, 1 or 2 mm at the other edge.

- **Gap at the shell side:** the flanges first touch at the flange tip (inner edge).
- **Gap at the flange tip:** the flanges first touch near the shell.

At the start the gap is open, so contact stabilization (a small damping of the contact) is used during the preload step only. It is switched off before the wall force is applied. Tension only, normal mesh.

![Tapered gap](figures/chart_flange_gap.png)

| Case | Bolt force at Z = 1500 kN (kN) | Extra bolt force, 0 → 1500 kN (kN) | Change of the extra force |
|---|---|---|---|
| Gap 2 mm, shell side | 2741.1 | 1061.1 | +16.3 % |
| Gap 1 mm, shell side | 2667.0 | 987.0 | +8.1 % |
| Perfect flange | 2592.8 | 912.8 | – |
| Gap 1 mm, flange tip | 2518.3 | 838.3 | −8.2 % |
| Gap 2 mm, flange tip | 2443.9 | 763.9 | −16.3 % |

The full table is in `results_flange/gap_summary.csv`.

**What it means**

- **Direction matters more than size.** A gap at the shell side makes the flanges touch at the tip. This gives the bolt the full prying lever, so the bolt gets more of the load. A gap at the flange tip does the opposite. This is why flange tolerances care about which way the flange is tilted.
- **The effect grows about linearly with the gap.** 1 mm gives ±8 %, 2 mm gives ±16 % of the extra bolt force. The extra force is what drives bolt fatigue.
- **The total bolt force at Z = 1500 kN changes less**, between −5.7 % and +5.7 %, because the preload is the same in every case.
- **The tilted flange also bends the bolt during tightening.** The beam bolt carries about 1.5 kNm per mm of gap. Using the section modulus $W = \pi d^3/32 = 25\,736\ \text{mm}^3$, a 2 mm gap gives $\sigma_b = M/W \approx 2.9\times10^6/25\,736 \approx 113$ MPa of bending stress. Compare this with the 522 MPa axial preload stress. The value is only approximate, because the bolt is a beam coupled to the washer area.
- **Coarse-mesh check:** the 2 mm shell-side case with 20 mm elements is within 0.5 % of the 10 mm mesh (2726 against 2741 kN).

**Limits.** These gaps are smooth, with the same tilt all around. Real gaps vary around the ring, and those local gaps cannot be modelled in one periodic segment. This is a sensitivity study, compared with our own perfect-flange result, not with a published curve.

## 5. What the gap means for bolt fatigue (L7, no new Abaqus run)

The bolt-force curves of sections 3 and 4 are turned into a bolt fatigue life:

- **Load:** the wall force per bolt segment cycles from 0 up to $Z_{max}$ and back, with constant amplitude.
- **Bolt stress range:**
  $$\Delta\sigma = \frac{F_b(Z_{max}) - F_b(0)}{A_s}, \qquad A_s = 2676\ \text{mm}^2 \ \text{(M64)}$$
  This is the axial stress only. The bolt bending from section 4 is not included.
- **S-N curve:** EN 1993-1-9, detail 50 (bolts in tension), with the size factor for M64:
  $$k_s = (30/64)^{0.25} = 0.827 \;\Rightarrow\; \Delta\sigma_C = 41.4\ \text{MPa}$$
  - slope $m = 3$ down to $\Delta\sigma_D = 30.5$ MPa
  - slope $m = 5$ down to the cut-off $\Delta\sigma_L = 16.7$ MPa
  - below the cut-off: no damage

![Bolt fatigue](figures/chart_flange_bolt_fatigue.png)

| $Z_{max}$ (kN) | Gap 2 mm, shell side | Perfect flange | Gap 2 mm, flange tip | Schmidt–Neuper |
|---|---|---|---|---|
| 600 | 1.1 × 10⁷ | no damage | no damage | 1.5 × 10⁶ |
| 700 | 1.7 × 10⁶ | 2.2 × 10⁷ | no damage | 4.2 × 10⁵ |
| 800 | 4.3 × 10⁵ | 2.5 × 10⁶ | 5.6 × 10⁷ | 1.7 × 10⁵ |
| 1000 | 5.4 × 10⁴ | 1.7 × 10⁵ | 7.6 × 10⁵ | 2.7 × 10⁴ |

The values are cycles to failure. The full table is in `results_flange/bolt_fatigue.csv`.

**What it shows**

- **The gap changes where the bolt starts to suffer.** With the perfect flange the bolt stress range stays under the
  cut-off up to $Z_{max}$ = 637 kN, so the bolt has unlimited life. With a 2 mm gap at the shell side this limit drops
  to 498 kN.
- **Just above that limit the life falls fast.** This is because the bolt force rises steeply once the flange opens.
  - At $Z_{max}$ = 700–800 kN the 2 mm shell-side gap gives a **6 to 13 times shorter** bolt life than the perfect flange.
  - A gap at the flange tip gives a longer life.
- **The Schmidt–Neuper hand method is much more conservative** than both FE results, because its bolt force is higher
  (section 3).
- **Limits:** these are constant-amplitude cycles and the axial bolt stress only. A real fatigue check uses the load
  spectrum of the turbine (damage summed with Miner's rule) and includes the bolt bending. This study compares the
  flange cases; it is not a life prediction.

## 6. Files

| File | What it does |
|---|---|
| `flange_segment.py` | Builds the `.inp` file, runs Abaqus and writes `flange_curve_<job>.csv` |
| `run_flange_TEST.bat`, `run_flange_ALL.bat`, `run_flange_p1/p2.bat` | Run the jobs (at most 2 cores each) |
| `auto_stop_stalled_flange.ps1/.bat` | A watcher that stops a run that has stalled |
| `run_flange_GAP_TEST.bat`, `run_flange_GAP_ALL.bat`, `run_flange_gap_g1/g2.bat`, `auto_stop_stalled_gap.ps1/.bat` | The tapered-gap study (section 4) |
| `make_flange_charts.py` | Builds both charts, `schmidt_neuper.csv` and `gap_summary.csv` (normal Python with matplotlib) |
| `flange_bolt_fatigue.py` | Section 5: bolt stress range, EN 1993-1-9 life, `bolt_fatigue.csv` and the fatigue chart |

## 7. Sources

- Madsen, C. A., Kragh-Poulsen, J.-C., Tage, K. J., Andreassen, M. J. (2017). *Analytical and numerical investigation of bolted steel ring flange connection for offshore wind monopile foundations.* IOP Conf. Ser.: Mater. Sci. Eng. 276, 012034 https://doi.org/10.1088/1757-899X/276/1/012034 (open access). Geometry, preload and Schmidt–Neuper values.
- Schmidt, H., Neuper, M. (1997). *Zum elastostatischen Tragverhalten exzentrisch gezogener L-Stöße mit vorgespannten Schrauben.* Stahlbau 66(3). The original method (not reproduced here).
- Liu et al. (2024), MDPI (CC BY). Background on flange modelling.
- EN 1993-1-9:2005 *Eurocode 3 – Fatigue*, Table 8.1 (detail 50, bolts in tension, size effect).

## 8. How AI was used

Claude (Anthropic) wrote the Python scripts and the hand calculation, and checked the results against the paper.
I set up the study, ran Abaqus, and checked every number and picture.
