# Case 04 – Cracked bend specimen: stress intensity factor (J-integral), BS 7910 assessment and fatigue crack growth

**Short version:** my Abaqus model of a cracked bend test specimen gave a stress intensity factor up to **2.7 % lower** than the formula in the ASTM E399 test standard (Srawley 1976). I tested the model three ways, and none of the tests changed the result. Then I compared it with a more exact published solution (Bakker, 1995). The model agrees with that solution to within **0.07 %** for every crack length from a/W = 0.1 to 0.7.

![FE vs the two published solutions](figures/chart_crack_vs_handbooks.png)

**Part 2 (Sections 6–9)** uses these FE values of K for two engineering questions, with Python only: is a crack safe (BS 7910 failure assessment diagram), and how long does it take to grow (BS 7910 fatigue crack growth)? For an assumed S355 bar loaded 10 → 20 kN, a 5 mm crack takes about **2.65 million cycles** to reach the critical length of about 30 mm; with the handbook K the life is **4.5 % shorter**.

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

![Stress in the cracked beam and around the crack tip](figures/picture_crack_stress_field.png)
*The stress for a/W = 0.5: tension opens the crack at the bottom, the top of the beam is in compression. Below, an
8 mm wide window around the crack tip with the mesh. The model is linear elastic, so the stress at the tip itself is not a
real value; the result used here is K from the J-integral.*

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

---

# Part 2: From K to "is it safe?" and "how long does it last?"

Part 1 answered one question: **how big is K?** Part 2 uses those FE values of K to answer the next two questions an integrity engineer asks. It needs no new FE runs, only Python.

![Failure assessment diagram](figures/chart_crack_fad.png)

![Crack growth](figures/chart_crack_growth.png)

## 6. Inputs (each one checked against a source)

| Input | Value | Source |
|---|---|---|
| Specimen | same as Part 1: W = 50, B = 25, S = 200 mm | Case 04 FE model |
| K for any crack length | the FE values; between the 7 FE crack lengths, the shape of Bakker's formula, scaled to pass through the FE points | Part 1 (FE agrees with Bakker within 0.07 %) |
| Steel | S355, **yield 345 MPa**, **tensile 470 MPa** | EN 10025-2 minimum values for plates 16 < t ≤ 40 mm (the bar is 25 mm thick) |
| Toughness K<sub>mat</sub> | 50, 100, 150 MPa√m | **Not a property of S355.** A sensitivity sweep, because toughness depends on temperature, delivery condition and welding |
| Crack growth law | BS 7910 two-stage **mean** curve, steel in air, R ≥ 0.5 | Constants as listed in TWI's paper on S355 crack growth (Table 1) |
| Load cycle | 10 → 20 kN, R = 0.5 (matches the R ≥ 0.5 law) | chosen |
| Start crack | a = 5 mm (a/W = 0.1) | chosen; the shortest crack the FE checked |

## 7. L1: Is the crack safe? (failure assessment diagram)

A crack can fail in two ways: it can **break** (fracture, controlled by K and the toughness), or the remaining steel can **yield through** (plastic collapse). The failure assessment diagram (FAD) checks both at once:

$$K_r = \frac{K_I}{K_{mat}}, \qquad L_r = \frac{P}{P_L}$$

The point $(L_r, K_r)$ must stay **inside** the failure line. I used the BS 7910 / R6 **Option 1** line, which needs only the yield and tensile strength:

$$f(L_r) = \left(1+\tfrac{1}{2}L_r^2\right)^{-1/2}\left[0.3+0.7\,e^{-\mu L_r^6}\right] \quad (L_r \le 1)$$

$$f(L_r) = f(1)\,L_r^{(N-1)/(2N)} \quad (1 < L_r < L_{r,max}), \qquad f = 0 \quad (L_r \ge L_{r,max})$$

$$\mu = \min\!\left(\frac{0.001E}{\sigma_y}, 0.6\right) = 0.6, \qquad N = 0.3\left(1-\frac{\sigma_y}{\sigma_u}\right) = 0.0798, \qquad L_{r,max} = \frac{\sigma_y+\sigma_u}{2\sigma_y} = 1.181$$

**Plastic collapse load of the cracked beam.** For 3-point bending, $P_L = 4M_L/S$. For a plane-strain ligament $b = W - a$ (von Mises):

$$P_L = C\,\frac{\sigma_y\,B\,(W-a)^2}{S}$$

- $C = 2/\sqrt{3} = 1.155$: the plastic moment of the plain ligament. This is the **lower, safer value** and is used for the main results.
- $C = 1.455$: a deep, sharp crack, which carries more because of constraint (Green and Hundy's factor 1.26 × 1.155). It is shown as a sensitivity.

**Checks:** $f(0) = 1.000$; $f(1)$ by hand $= 1.5^{-1/2}(0.3 + 0.7e^{-0.6}) = 0.5586$, the same as the code; the line is continuous at $L_r = 1$; $P_L$ at a/W = 0.5 by hand = 31 123 N, the same as the code.

**Results at P = 20 kN (critical crack, where the point reaches the line):**

| K<sub>mat</sub> (MPa√m) | Critical crack, C = 1.155 | Critical crack, C = 1.455 | What decides it |
|---|---|---|---|
| 50 | 26.5 mm (a/W = 0.53) | 27.5 mm | fracture (L<sub>r</sub> = 0.73) |
| 100 | 30.0 mm (a/W = 0.60) | 31.7 mm | mostly collapse (L<sub>r</sub> = 1.01) |
| 150 | 30.6 mm (a/W = 0.61) | 32.5 mm | collapse (L<sub>r</sub> = 1.07) |

**What it means:**
- For a tough steel, **toughness hardly matters.** Going from 100 to 150 MPa√m moves the critical crack by only 0.6 mm, because the remaining ligament is close to plastic collapse. The choice of collapse load (C) moves it by 1 to 2 mm, so it matters more than the toughness.
- With the handbook K instead of the FE K, the critical crack changes by less than 0.1 mm. The 2.7 % difference of Part 1 does not matter here, because the critical cracks are long (a/W ≈ 0.5 to 0.6), where the difference is under 0.7 %.

## 8. L2: How long does it last? (fatigue crack growth)

The crack grows a little in every load cycle. BS 7910 gives a two-stage law (da/dN in mm/cycle, ΔK in N/mm<sup>1.5</sup>):

$$\frac{da}{dN} = 4.80\times10^{-18}\,\Delta K^{5.10} \quad (\Delta K < 196), \qquad \frac{da}{dN} = 5.86\times10^{-13}\,\Delta K^{2.88} \quad (\Delta K \ge 196)$$

The number of cycles from the start crack $a_0$ to the critical crack $a_c$ (from L1) is

$$N = \int_{a_0}^{a_c} \frac{da}{\dfrac{da}{dN}\big(\Delta K(a)\big)}, \qquad \Delta K(a) = K(a, \Delta P), \quad \Delta P = 10\ \text{kN}$$

solved with Simpson's rule.

**Checks:**
- **Units of the law:** the two stages must meet at ΔK = 196. They give 2.354 × 10<sup>-6</sup> and 2.342 × 10<sup>-6</sup> mm/cycle there (exact meeting point 195.6), so the constants and units are consistent.
- **The integrator on a case with an exact answer** (crack in a wide plate, $K = \Delta\sigma\sqrt{\pi a}$): exact 608 677 cycles, code 608 677 cycles (difference 2 × 10<sup>-9</sup> %).
- **Step size:** steps of 0.02 / 0.01 / 0.005 mm change the life by less than 0.001 %.
- **Hand check of the start:** ΔK = 186.4 N/mm<sup>1.5</sup> (stage A), so da/dN = 1.8 × 10<sup>-6</sup> mm/cycle. Growing the first 5 mm at a few × 10<sup>-6</sup> mm/cycle takes about 1.5 million cycles; the code gives 1.52 million.

**Results (toughness 100 MPa√m):**

| K used | Life to the critical crack | Difference |
|---|---|---|
| FE (Abaqus) | 2.65 million cycles | – |
| Handbook (ASTM E399) | 2.53 million cycles | −4.5 % |

- **57 % of the life is spent growing from 5 to 10 mm.** The crack grows slowly while it is small, and very fast near the end.
- **Toughness hardly changes the life:** 2.62 / 2.65 / 2.65 million cycles for 50 / 100 / 150 MPa√m. The last few millimetres take very few cycles, so a different critical crack length barely matters.
- **The handbook error now matters**, because the life is decided at short cracks, exactly where the handbook K is most wrong (2.7 % at a/W = 0.1). The life for 0.1 → 0.2 W is 6.4 % shorter with the handbook K, and the total life 4.5 % shorter. For fatigue this is on the **safe** side. For toughness testing (Part 1) the same error is on the **unsafe** side.

## 9. Limits (what this is not)

- It is a demonstration on a test specimen, not the assessment of a real component. The toughness values are a sweep, not measured data.
- The crack growth law is the BS 7910 **mean** curve. A design assessment would use the upper-bound curve (mean + 2 standard deviations), which gives shorter lives.
- The Option 1 line used here is the one for steels **without** a yield plateau. S355 can show a yield plateau (Lüders band). BS 7910 then uses a different, more severe line, which is not included here.
- Near the end of the life the ligament is close to yield, so the linear-elastic ΔK is only approximate there. This affects only the last few per cent of the life.
- ΔK at the start (5.9 MPa√m) is well above the threshold where cracks stop growing in steel, so no threshold was used.

## 10. Files

| File | What it does |
|---|---|
| `crack_senb_study.py` | Writes the input files, runs Abaqus, reads J and K. Run with `abaqus python crack_senb_study.py` (no CAE needed). |
| `crack_senb_followup.py` | The 4 model variants of section 4.3 |
| `compare_bakker.py` | Adds Bakker (1995) eq. (20b) to the results → `comparison_bakker.csv` |
| `make_crack_charts.py` | Makes the charts and the mesh picture (Python 3 + matplotlib) |
| `run_crack_study.bat`, `run_crack_followup.bat`, `README_HOW_TO_RUN.txt` | How to run on Windows |
| `results_crack/` | `crack_results.csv`, `contours.csv`, `comparison_bakker.csv`, `summary.txt`, one example input file |
| `results_crack_followup/` | `followup_results.csv`, `summary.txt` |
| `crack_inputs.py` | All inputs with their sources: geometry, S355 values, K from the FE results, limit load, the FAD line, the crack growth law |
| `crack_fad.py` | L1: checks of the FAD line, assessment points, critical crack lengths → `results_fad_growth/fad_*.csv`, `fad_summary.txt` |
| `crack_growth.py` | L2: integrator check, lives, handbook-vs-FE comparison → `results_fad_growth/growth_*.csv`, `growth_summary.txt` |
| `make_crack_part2_charts.py` | The two charts |
| `results_fad_growth/` | `fad_summary.txt`, `fad_critical.csv`, `fad_points.csv`, `fad_curve.csv`, `growth_summary.txt`, `growth_lives.csv`, `growth_curve.csv` |

Abaqus 2024, Abaqus/Standard, linear elastic. Each run takes a few seconds on one core.

Part 2 needs no Abaqus. Run in this order (Python 3 + matplotlib): `python crack_fad.py`, `python crack_growth.py`, `python make_crack_part2_charts.py`.

## 11. References

- ASTM E399, *Standard Test Method for Linear-Elastic Plane-Strain Fracture Toughness of Metallic Materials* (SENB K-calibration).
- J.E. Srawley, *Wide range stress intensity factor expressions for ASTM E399 standard fracture toughness specimens*, Int. J. Fracture 12 (1976) 475–476.
- A.D. Bakker, *Evaluation of elastic fracture mechanics parameters for bend specimens*, Int. J. Fracture 71 (1995) 323–343. https://doi.org/10.1007/BF00037813
- BS 7910:2019, *Guide to methods for assessing the acceptability of flaws in metallic structures*, BSI (Option 1 failure assessment line; fatigue crack growth laws).
- EN 10025-2, *Hot rolled products of structural steels – Part 2: Non-alloy structural steels* (S355 minimum properties).
- C. Johnston (TWI), *Fatigue crack growth rate of modern grade S355 steel*, TWI published paper, Table 1 (BS 7910 mean-curve constants). https://www.twi-global.com/technical-knowledge/published-papers/fatigue-crack-growth-rate-of-modern-grade-s355-steel
- A.G. Miller, *Review of limit loads of structures containing defects*, Int. J. Pres. Ves. & Piping 32 (1988) 197–327.
- A.P. Green and B.B. Hundy, *Initial plastic yielding in notch bend tests*, J. Mech. Phys. Solids 4 (1956) 128–144.

## 12. How this was made

The scripts, the checks and this report were written with an AI assistant (Claude), working from my instructions. I decided what to test, ran every analysis in Abaqus myself, and checked the numbers against the hand calculation and the two published solutions. For Part 2 I chose the inputs and checked every formula, number and chart against the sources and hand calculations in Sections 6–8.
