# Case 08 – Pressure vessel wall: stress linearization (ASME VIII-2 / EN 13445-3) and elements through the thickness

**Short version:** pressure-vessel codes (ASME VIII-2, EN 13445-3) do not check the raw FE stress. They split the stress through the wall into a **membrane** part (constant), a **bending** part (a straight line) and a **peak** (the rest), and they check each part against its own limit. I did this split ("stress linearization") on a thick pipe under internal pressure, where the exact answer (Lamé) is known, for 3 wall thicknesses, 2 element types and 1 to 16 elements through the wall (30 Abaqus runs).

- With **8-node elements (CAX8)**, 2 to 4 elements through the wall give membrane + bending within 0.2 %.
- With **4-node elements (CAX4)**, 1 element gives membrane + bending up to **26 % too low** (on the unsafe side), because it does not see the bending at all. You need 8 to 16 elements.
- The **membrane** part was exact in every run, because it is just force balance.

![Elements through the wall](figures/chart_pipe_elements_through_wall.png)

![The split](figures/chart_pipe_linearization.png)

![Hoop stress with 1 and with 16 elements through the wall](figures/pic_C08_hoop_1el_vs_16el.png)

*Hoop stress (MPa) for b/a = 1.5 (a 100 mm, b 150 mm, p 100 MPa), the axisymmetric model shown as a 270° ring.
One 4-node element gives 200 MPa everywhere: that is exactly the membrane value $p\,a/t$, but there is no change
through the wall, so the bending part is missed. 16 eight-node elements give 260.1 MPa inside and 160 MPa outside,
as Lamé.*

---

## 1. The exact answer (Lamé)

Closed-end pipe, inner radius $a$, outer radius $b$, wall $t = b - a$, internal pressure $p$, $K = p\,a^2/(b^2-a^2)$:

$$\sigma_\theta(r) = K\left(1+\frac{b^2}{r^2}\right), \qquad \sigma_r(r) = K\left(1-\frac{b^2}{r^2}\right), \qquad \sigma_z = K$$

## 2. The split (ASME VIII-2 Annex 5-A)

Along a line through the wall, with $x$ measured from the inside ($0 \le x \le t$):

$$\sigma_m = \frac{1}{t}\int_0^t \sigma\,dx, \qquad \sigma_b = \frac{6}{t^2}\int_0^t \sigma\left(\frac{t}{2}-x\right)dx$$

$\sigma_b$ is the bending value at the inner surface. The peak is what is left: $\sigma_{peak} = \sigma(0) - \sigma_m - \sigma_b$. As in Annex 5-A, bending is taken for the hoop and axial stresses only, not for the radial stress.

For the Lamé stresses these integrals can be done by hand (I derived them and checked them numerically):

$$\sigma_{\theta,m} = \frac{p\,a}{t}, \qquad \sigma_{\theta,b} = \frac{6}{t^2}\,K\,b^2\left[\frac{(a+b)\,t}{2ab} - \ln\frac{b}{a}\right], \qquad \sigma_{r,m} = -\frac{p\,a}{a+b}$$

The hoop membrane stress is **exactly** the thin-wall formula $p\,a/t$ for any wall thickness. It is the average hoop stress, so it follows from force balance alone.

The code limits are checked with the von Mises stress of the membrane part ($P_m$) and of membrane + bending ($P_m + P_b$) at the surface.

## 3. The model (written by a Python script, no CAE)

| Item | Value |
|---|---|
| Pipe | inner radius $a$ = 100 mm; $b/a$ = 1.2, 1.5, 2.0 |
| Load | $p$ = 100 MPa inside, closed ends (axial pull $K$ on the top, which stays flat as in the exact case) |
| Steel | elastic, E = 210 GPa, ν = 0.3 |
| Elements | CAX8 (8-node) and CAX4 (4-node, full integration), 1, 2, 4, 8, 16 through the wall, 2 high |
| Line | at mid-height; nodal stresses averaged between the elements, then integrated exactly along the line (quadratic per element for CAX8, linear for CAX4) |

**Checks before the runs:**
- A second solver (CalculiX) gave the inner-wall radial movement within 0.01 % of the exact value (0.12666 vs 0.12667 mm, 0.0053 %), so loads and supports are right.
- The split code was fed the exact Lamé stresses: membrane 200.000 (exact 200.000), bending 48.391 (exact 48.391) MPa.

## 4. Results

Error of $P_m + P_b$ (von Mises, inner surface) against the exact value:

| Elements through the wall | CAX8, b/a 1.2 | CAX8, 1.5 | CAX8, 2.0 | CAX4, b/a 1.2 | CAX4, 1.5 | CAX4, 2.0 |
|---|---|---|---|---|---|---|
| 1 | +0.06 % | +0.40 % | +1.31 % | −8.5 % | −17.2 % | −26.2 % |
| 2 | +0.01 % | +0.04 % | +0.17 % | −4.3 % | −8.8 % | −13.6 % |
| 4 | 0.00 % | +0.00 % | +0.02 % | −1.3 % | −2.8 % | −4.4 % |
| 8 | 0.00 % | 0.00 % | 0.00 % | −0.37 % | −0.77 % | −1.23 % |
| 16 | 0.00 % | 0.00 % | 0.00 % | −0.10 % | −0.20 % | −0.33 % |

- **Membrane** ($\sigma_{\theta,m}$): exact to 0.07 % or better in all 30 runs (CAX4: exact to the printed digits).
- **Example (b/a = 2, CAX8, 8 elements):** membrane 100.00 MPa (exact 100.00), bending 45.484 (exact 45.482), peak 21.78 (exact 21.18). The peak is the small difference of two large numbers, so it is the most sensitive part. It only matters for fatigue.
- **The total stress at the inner surface** converges more slowly than $P_m + P_b$. With CAX4 it is still 4.7 % low with 16 elements (b/a = 2). If you need the peak (fatigue), use quadratic elements or many linear ones.

## 5. What it means

- The split itself is simple. The risk is in the mesh: **linear elements with 1–2 elements through the wall under-predict membrane + bending, which is on the unsafe side**, and they do it silently.
- With quadratic elements, 3–4 through the wall is enough for the code check. This matches the usual advice in design-by-analysis guidance.
- This case is the linear first half of a nozzle check (S6). The same split is used at a nozzle, where no exact answer exists.

## 6. Files

| File | What it does |
|---|---|
| `pipe_linearize.py` | Writes the input files, runs Abaqus, reads the stresses along the wall, does the split, compares with the exact values → `results_pipe/` |
| `run_pipe_linearize_laptop.bat` | Runs it (`abaqus python pipe_linearize.py`), 1 core, about 10 minutes for 30 runs |
| `make_pipe_charts.py` | The two charts (Python 3 + matplotlib) |
| `results_pipe/` | `pipe_results.csv` (one line per run), `pipe_paths.csv` (stress at every node of every line), `run_log.txt` |

## 7. References

- ASME Boiler and Pressure Vessel Code, Section VIII, Division 2, Annex 5-A (stress linearization).
- EN 13445-3, *Unfired pressure vessels – Part 3: Design*, Annex C (design by analysis, stress categories).
- D. Mackenzie, *Stress linearization concepts and restrictions in elastic design by analysis*, ASME PVP 2017 (open copy: University of Strathclyde repository).
- G. Lamé, *Leçons sur la théorie mathématique de l'élasticité des corps solides*, 1852 (thick cylinder).

## 8. How this was made

The scripts, the checks and this report were written with an AI assistant (Claude), working from my instructions. I ran every analysis in Abaqus myself and checked the numbers against the exact solution.
