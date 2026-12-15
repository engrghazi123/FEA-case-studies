# Case 13c – Ship impact on the IEA 15 MW monopile in LS-DYNA: strain-rate effect (Cowper–Symonds)

**Status (4 Dec 2026): done.** Chart and pictures added 10 Dec 2026. A check of [Case 13](../Case13_Monopile_Dent/) step 2.

**In one sentence:** steel gets a little stronger when it is deformed fast; adding this effect (Cowper–Symonds) makes
the dent only **2–4 % smaller**, so the Case 13 results without it are slightly on the safe (deep) side.

## What was run

The Case 13 step 2 model, unchanged (IEA 15 MW monopile, full shell model, rigid ship plate B = 0.5 D at the
waterline), with one change: the monopile steel gets a strain-rate effect,

$$\sigma_y(\dot\varepsilon) = f_y\left[1 + \left(\frac{\dot\varepsilon}{C}\right)^{1/P}\right]$$

(LS-DYNA MAT_024 with C, P and the viscoplastic option VP = 1). Two sets of constants that are common in the literature:
C = 40.4 1/s, P = 5 (classic mild-steel values, the larger effect) and C = 3200 1/s, P = 5 (often used for
higher-strength steel, a smaller effect). The runs end at 1.5 s (the deepest dent is at about 0.85 s).

## Results

| Run | Energy | C (1/s) | Dent, no strain rate (Case 13) | Dent with strain rate | Change | DNV dent | FE / DNV |
|---|---:|---:|---:|---:|---:|---:|---:|
| Bow, 5500 t at 2 m/s | 11 MJ | 40.4 | 1006 mm | **966 mm** | −4.0 % | 937 mm | 1.03 |
| Bow, 5500 t at 2 m/s | 11 MJ | 3200 | 1006 mm | **987 mm** | −1.9 % | 937 mm | 1.05 |
| Bow, 5500 t at 3 m/s | 24.75 MJ | 3200 | 1486 mm | **1438 mm** | −3.2 % | 1620 mm | 0.89 |

- The strain-rate effect is **small**: the dent gets 2–4 % smaller, the peak force 1–3 % larger.
- The reason: the impact is slow for the steel (a ship at 2–3 m/s against a 10 m tube), so the strain rates stay low.
- Case 13's conclusion does not change: on the real monopile the dent is close to the DNV value (bow impacts with strain rate: −11 % to +5 %).

![Contact force against dent depth, with and without strain rate](figures/chart_S15_force_dent.png)

![The dent at its deepest point, without and with strain rate](figures/pic_S15_dent_11MJ_compare.png)

*Plastic strain at the deepest dent (bow, 11 MJ), same camera and colour scale (0–0.10). Without strain rate the
largest plastic strain is 0.148, with C = 40.4 1/s 0.129. The shape of the dent is the same; it is a little shallower.*

## Checks

| Check | Result |
|---|---|
| Normal termination | all 3 runs (23–30 min each on 12 cores) |
| Energy ratio, 0–1.0 s | 0.983–1.000 |
| Hourglass / internal energy at 1.0 s | 0.2–0.3 % |

## Files

| File | What it does |
|---|---|
| `monopile_impact_k.py` | the Case 13 step 2 generator with the strain-rate jobs (`jobs()`) |
| `run_S15_ALL.bat`, `run_S15_A.bat`, `run_S15_B.bat`, `run_one.bat`, `find_lsdyna.bat` | run the jobs (2 chains x 12 cores) |
| `post/post_S15.py` | reads the `binout` files and writes `results_S15/S15_results.csv` |
| `post/post_S15_curves.py` | dent and contact force against time for the 3 runs and the 2 Case 13 runs → `results_S15/S15_curves.csv` |
| `post/make_S15_charts.py` | the chart `figures/chart_S15_force_dent.png` (Python 3 + matplotlib) |
| `post/make_S15_pictures.py` | the pictures `figures/pic_S15_*.png` straight from the `d3plot` files (lasso-python + pyvista) |

Large files (`d3plot`, `binout`) are not stored in this repository.

## References

1. G.R. Cowper, P.S. Symonds (1957). *Strain-hardening and strain-rate effects in the impact loading of cantilever beams.*
   Brown University, Technical Report No. 28.
2. DNV-RP-C204, *Structural design against accidental loads* (denting curve, Eq. 3.6); DNV-OS-A101 (impact energies).
