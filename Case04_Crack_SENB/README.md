# Case 04: When the reference formula is the less accurate one: K<sub>I</sub> of a cracked 3-point bend specimen

**Short version:** my Abaqus model of a cracked bend test specimen gave a stress intensity factor up to **2.7 % lower** than the formula in the ASTM E399 test standard (Srawley 1976). I tested the model three ways, and none of the tests changed the result. Then I compared it with a more exact published solution (Bakker, 1995). The model agrees with that solution to within **0.07 %** for every crack length from a/W = 0.1 to 0.7.

![FE vs the two published solutions](figures/chart_crack_vs_handbooks.png)

---

## 1. The problem

The specimen is the single-edge notched bend specimen (SENB) used in fracture toughness tests (ASTM E399):

| Item | Value |
|---|---|
| Height W | 50 mm |
| Thickness B | 25 mm |
| Span between supports S | 200 mm (S/W = 4) |
| Beam end past each support | 12.5 mm (0.25 W) |
| Load P (at mid-span) | 10 kN |
| Material | linear elastic steel, E = 210 GPa, ν = 0.3 |
| State | plane strain |
| Crack lengths | a/W = 0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7 |

Units in the files are mm, N and MPa, so K is in MPa·√mm (divide by 31.62 for MPa·√m).

## 2. The model (all written by Python scripts)

![Model and mesh](figures/picture_crack_model_mesh.png)

- **Half model.** The crack lies on the line of symmetry, so only one half is modelled. Below the crack tip the symmetry line is left free (that is the crack face). Above the tip it is held in the horizontal direction.
- **Mesh.** The script writes the Abaqus input file directly, without Abaqus/CAE. The mesh is structured, with 8-node plane-strain elements (CPE8). It is finest at the crack tip (0.05 mm) and grows smoothly to 2 mm away from it.
- **Load and support.** The load is a point load on the symmetry line (P/2 on the half model). The support is a roller on one node.
- **Output.** Abaqus `*Contour Integral` gives the J-integral on 10 rings (contours) around the tip, plus Abaqus' own K<sub>I</sub>. J is converted to K with the plane-strain relation:

$$K_I = \sqrt{\frac{E\,J}{1-\nu^2}}$$

## 3. The two published solutions

**ASTM E399 / Srawley (1976).** This is the formula in the test standard, with a stated accuracy of ±0.5 %:

$$K_I = \frac{P\,S}{B\,W^{3/2}}\, f\!\left(\tfrac{a}{W}\right), \qquad f(x) = \frac{3\sqrt{x}\,\left[1.99 - x(1-x)\left(2.15 - 3.93x + 2.7x^2\right)\right]}{2\,(1+2x)\,(1-x)^{3/2}}$$

**Bakker (1995), eq. (20b), S/W = 4.** Bakker's solution includes the effect of the concentrated load, which disturbs the bending stresses near the crack. The older formula does not include it:

$$K_I = \sigma_b \sqrt{\pi a}\;\frac{f_K(\alpha)}{(1-\alpha)^{3/2}}, \qquad \sigma_b = \frac{3PS}{2BW^2}, \qquad \alpha = \frac{a}{W}$$

$$f_K(\alpha) = \frac{1.0731 - \alpha(1-\alpha)\left(1.1980 - 5.1240\,\alpha + 7.3327\,\alpha^{1.5} - 3.1403\,\alpha^2\right)}{1 + 1.8706\,\alpha}$$

**Hand check at a/W = 0.5:** P·S/(B·W<sup>1.5</sup>) = 10 000 × 200 / (25 × 353.55) = 226.27 MPa·√mm. Then f(0.5) = 2.663, so K = 602.45 MPa·√mm. The script gives the same value.

## 4. Results

### 4.1 Model checks (a/W = 0.5)

![Mesh and contour checks](figures/chart_crack_checks.png)

| Tip element (mm) | Elements | K from J | vs ASTM | vs Bakker |
|---|---|---|---|---|
| 0.5 | 2 074 | 596.20 | −1.04 % | −0.34 % |
| 0.2 | 3 036 | 597.39 | −0.84 % | −0.14 % |
| 0.1 | 3 976 | 597.79 | −0.77 % | −0.07 % |
| **0.05** (used) | 4 864 | 597.99 | −0.74 % | −0.04 % |
| 0.025 | 5 994 | 598.10 | −0.72 % | −0.02 % |

- **Mesh:** halving the tip element from 0.05 to 0.025 mm changes K by only 0.02 %.
- **Path independence:** J is the same on contours 3 to 10 within 0.001 %. Contour 1 is about 1.3 % low (0.65 % in K), which is normal because it passes through the elements at the tip.
- **Element type:** reduced integration (CPE8R) gives 598.03, a 0.007 % difference.
- **Abaqus' own K<sub>I</sub>** agrees with the K from J within 0.04 % on the mesh used (0.05 mm).

### 4.2 All crack lengths (tip element 0.05 mm)

| a/W | K from J | ASTM E399 (Srawley) | Bakker 1995 | FE vs ASTM | FE vs Bakker |
|---|---|---|---|---|---|
| 0.1 | 186.38 | 191.65 | 186.45 | **−2.75 %** | −0.04 % |
| 0.2 | 262.87 | 265.84 | 262.83 | −1.12 % | +0.02 % |
| 0.3 | 342.46 | 344.22 | 342.60 | −0.51 % | −0.04 % |
| 0.4 | 445.89 | 448.43 | 446.20 | −0.57 % | −0.07 % |
| 0.5 | 597.99 | 602.45 | 598.23 | −0.74 % | −0.04 % |
| 0.6 | 847.86 | 853.42 | 847.81 | −0.65 % | +0.01 % |
| 0.7 | 1321.15 | 1323.78 | 1321.12 | −0.20 % | +0.00 % |

(K in MPa·√mm, P = 10 kN.)

### 4.3 Trying to break my own model (a/W = 0.1 and 0.5)

![Investigation](figures/chart_crack_investigation.png)

Before blaming the formula, I changed the three things that most often cause errors like this:

| Variant | What changed | a/W = 0.1 | a/W = 0.5 |
|---|---|---|---|
| base | as above | −2.745 % | −0.740 % |
| fine | largest element 2 → 1 mm, slower growth (≈2.7× more elements) | −2.745 % | −0.740 % |
| overhang | beam ends 1.0 W past the supports instead of 0.25 W | −2.745 % | −0.740 % |
| patch | load and supports spread over 2 mm flat pads | −3.224 % | −2.040 % |

(All values are vs the ASTM formula.)

- A finer mesh and a longer beam change nothing.
- The flat pads make the difference **bigger**. A flat pad clamps the beam's rotation at the support, while the test (and both formulas) assume free rollers. So the point-node model is the right one.
- An independent check in a second solver (CalculiX, using the compliance method) also gave a K about 0.6–0.7 % below ASTM at a/W = 0.4–0.6.

## 5. What it means

- The FE model is not the problem. Compared with the more exact solution, the formula in the test standard gives a K that is slightly too high for this geometry, by up to 2.7 % for short cracks. Bakker (1995) explains why: the point load disturbs the bending stresses near the crack, and the older formula ignores this.
- For a toughness test, a formula that gives a K that is too high also gives a toughness value that is slightly too high. So the error is not on the safe side. In the crack range that ASTM E399 allows for a valid test (a/W = 0.45–0.55) it is only about 0.7 %. It grows to 2.7 % for short cracks, where the same formula is often used outside the standard, for example for fatigue-crack and shallow-crack specimens or to check FE models.
- **The general lesson:** when your model disagrees with a reference formula, first try to break your own model. If it survives, look for a better reference before you "fix" the model to match.

## 6. Files

| File | What it does |
|---|---|
| `crack_senb_study.py` | Writes the input files, runs Abaqus, reads J and K. Run with `abaqus python crack_senb_study.py` (no CAE needed). |
| `crack_senb_followup.py` | The 4 model variants of section 4.3 |
| `compare_bakker.py` | Adds Bakker (1995) eq. (20b) to the results → `comparison_bakker.csv` |
| `make_crack_charts.py` | Makes the charts and the mesh picture (Python 3 + matplotlib) |
| `run_crack_study.bat`, `run_crack_followup.bat`, `README_HOW_TO_RUN.txt` | How to run on Windows |
| `results_crack/` | `crack_results.csv`, `contours.csv`, `comparison_bakker.csv`, `summary.txt`, one example input file |
| `results_crack_followup/` | `followup_results.csv`, `summary.txt` |

Abaqus 2024, Abaqus/Standard, linear elastic. Each run takes a few seconds on one core.

## 7. References

- ASTM E399, *Standard Test Method for Linear-Elastic Plane-Strain Fracture Toughness of Metallic Materials* (SENB K-calibration).
- J.E. Srawley, *Wide range stress intensity factor expressions for ASTM E399 standard fracture toughness specimens*, Int. J. Fracture 12 (1976) 475–476.
- A.D. Bakker, *Evaluation of elastic fracture mechanics parameters for bend specimens*, Int. J. Fracture 71 (1995) 323–343. https://doi.org/10.1007/BF00037813

## 8. How this was made

The scripts, the checks and this report were written with an AI assistant (Claude), working from my instructions. I decided what to test, ran every analysis in Abaqus myself, and checked the numbers against the hand calculation and the two published solutions.
