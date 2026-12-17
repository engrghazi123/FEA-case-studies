# Case 24 – Rotating steel disc: centrifugal stresses and Campbell diagram (critical speeds) vs. closed form and Ritz

**Status (16 Dec 2026): complete – laptop runs L24 TEST and FULL.**

**In one sentence:** I spun a thin steel disc in Abaqus, checked its stresses against the textbook solution and built
its Campbell diagram: Abaqus gives the stresses within **0.2 %** and the critical speeds within **0.6 %** of an
independent hand solution, and I show how one wrong switch (NLGEOM=NO) would put the first critical speed **35 % too
low**.

![Campbell diagram](figures/chart_L24_campbell.png)

---

## 1. Why this problem

Discs that spin – circular saw blades, grinding wheels, turbine and compressor discs, brake discs, hard-disk platters –
must be checked for two things: the **stress** from the centrifugal force, and **resonance**. A spinning disc gets
stiffer (the centrifugal force stretches it), so its natural frequencies rise with speed. Seen from the fixed frame,
each vibration pattern with n nodal diameters travels around the disc as a forward and a backward wave. At the
**critical speed** the backward wave stands still: any small fixed force (a guide, a rubbing part, a jet of air) can
then build up large vibration. The Campbell diagram shows the frequencies against speed and where these crossings are.

## 2. The disc (my picks)

| Item | Value |
|---|---|
| Bore (clamping) radius a | 50 mm |
| Outer radius b | 250 mm |
| Thickness t | 4 mm (saw-blade / thin rotor proportion) |
| Steel | E = 210 GPa, ν = 0.3, ρ = 7850 kg/m³, linear elastic |
| Support | clamped at the bore (stresses also for a disc with a free bore) |
| Speeds | 0 – 10 500 rpm (largest von Mises stress 317 MPa at 10 500 rpm, 233 MPa at 9000 rpm) |

## 3. The model (Abaqus/Standard, `disc_campbell.py` writes the .inp files; no Abaqus/CAE)

- Full 360° disc, **S8R** shells on a regular polar grid, written node by node. Three meshes:
  C 8 × 48 (384 elements), M 16 × 96 (1536), F 32 × 192 (6144).
- Centrifugal load `*DLOAD … CENTRIF, ω²` about the disc axis (magnitude ω², as in the Abaqus 2024/2025 element
  library – confirmed by the stress check).
- **Stress runs:** linear static at 6000 rpm, bore free (only rigid-body motion held) and bore clamped.
- **Campbell runs:** a frequency step at 0 rpm, then for each speed a static step with the centrifugal load
  (NLGEOM=YES) followed by a frequency step (40 modes) about that pre-stressed state.
- Every mode is sorted automatically by its number of **nodal diameters n** (Fourier analysis of the out-of-plane
  displacement at the rim), **nodal circles s** (sign changes along a radius) and its out-of-plane share.
- **Lesson run:** the same Campbell run with NLGEOM=NO.

## 4. The independent checks (`disc_theory.py`, no Abaqus)

- **Stresses:** the plane-stress solution u = C₁r + C₂/r − (1 − ν²)ρω²r³/(8E). With a free bore it is the classical
  Timoshenko & Goodier formula (checked symbolically); with a clamped bore C₁, C₂ follow from u(a) = 0, σ_r(b) = 0.
- **Frequencies:** Rayleigh-Ritz for a Kirchhoff plate, clamped at the bore and free at the rim, with the in-plane
  spin stresses added to the stiffness. At 0 rpm it equals the exact Bessel-function solution within 0.01 %
  (`calculix_check/exact_check.py`).
- **Second solver:** CalculiX on the same mesh before the Abaqus runs: stresses within 0.5 %, 0 rpm frequencies
  within 0.8 % (`calculix_check/`).

## 5. Results

### 5.1 Stresses at 6000 rpm

![Stresses](figures/chart_L24_stress.png)

| Mesh | Free bore: largest error (radial / hoop, % of peak hoop) | Clamped bore: largest error |
|---|---|---|
| C 8 × 48 | 1.55 % / 1.47 % | 1.57 % / 1.77 % |
| M 16 × 96 | 0.53 % / 0.51 % | 0.58 % / 0.66 % |
| F 32 × 192 | 0.16 % / 0.15 % | 0.16 % / 0.21 % |

The radial displacement of bore and rim (free disc) equals the theory to all five digits printed (0.03837 and
0.04796 mm). Clamping the bore changes the stress picture completely: the peak moves from the **hoop** stress at a
free bore (161 MPa) to the **radial** stress at the clamp (117 MPa); at the clamp the hoop stress is only ν × the
radial stress, because the clamp stops the hoop strain.

### 5.2 Natural frequencies and Campbell diagram

All s = 0 modes, n = 0–6, at all 8 speeds: Abaqus is within **0.05–0.49 %** of Ritz (slightly lower, more for higher
n – most likely the shear and rotary-inertia flexibility of the S8R shell, which the Kirchhoff plate leaves out).
The three meshes give the same frequencies within 0.05 %.

| n | 0 rpm (Abaqus / Ritz, Hz) | 9000 rpm (Abaqus / Ritz, Hz) | Critical speed Abaqus (rpm) | Critical speed Ritz (rpm) | Difference |
|---|---|---|---:|---:|---:|
| 0 | 82.6 / 82.6 | 163.2 / 163.4 | none | none | – |
| 1 | 76.6 / 76.7 | 184.3 / 184.4 | none | none | – |
| 2 | 102.5 / 102.8 | 249.5 / 249.6 | 4717 | 4733 | −0.3 % |
| 3 | 200.6 / 201.1 | 356.9 / 357.3 | 5317 | 5333 | −0.3 % |
| 4 | 347.4 / 348.5 | 502.2 / 503.2 | 6541 | 6567 | −0.4 % |
| 5 | 531.9 / 534.0 | 683.3 / 685.3 | 7781 | 7819 | −0.5 % |
| 6 | 751.6 / 755.3 | 899.6 / 903.2 | 8994 | 9046 | −0.6 % |

- The Abaqus critical speeds come from a fit of the classical Southwell form f² = f₀² + B·(rpm/60)² to the 8 Abaqus
  points of each mode (fit error below 0.05 % for n ≥ 2), then f = n·rpm/60. Meshes C and F give the same critical
  speeds within 5 rpm.
- **n = 0 and n = 1 have no critical speed:** their Southwell coefficient B (0.87 and 1.24) is close to or above n², so
  the spin stiffens them as fast as the speed line rises. For n ≥ 2, B < n² and the backward wave reaches zero.
- The lowest critical speed of this disc is **about 4720 rpm (n = 2)**; a saw of this size would be run well below it.

### 5.3 How the disc vibrates (same scale)

![Mode shapes at 0 and 9000 rpm](figures/chart_L24_modes.png)

*Abaqus mesh M, out-of-plane displacement of each mode divided by its largest value, so all pictures use the same
colour scale; black lines are node lines. Top: standing still; bottom: 9000 rpm. The shapes hardly change with speed
(the pattern of each mode pair can turn, because the cos and sin modes have the same frequency); only the frequency
rises – by 1.3 to 2.4 times for these modes. For n = 0, s = 1 the node circle moves slightly outwards at speed.*

### 5.4 Lesson: NLGEOM=NO in the static step

![NLGEOM lesson](figures/chart_L24_nlgeom.png)

With NLGEOM=NO the frequency step does not include the spin stresses: at 9000 rpm Abaqus simply gives the 0 rpm
frequencies again (17–59 % too low), and the first critical speed drops from about 4730 to about **3080 rpm**; n = 1
even shows a false critical speed at about 4600 rpm. No error or warning is printed – only a check against a hand
solution shows it.

## 6. Limits

- Flat disc of constant thickness, linear elastic, no temperature, no blades or teeth, no cutting forces.
- Only out-of-plane (transverse) modes are compared; in-plane modes were sorted out (out-of-plane share < 0.9).
- The forward/backward waves are from the rotating-frame result plus ± n·speed; the clamp is perfectly rigid and the
  disc perfectly round (no splitting of the mode pairs).
- Critical speed only: no damping, no forced response amplitude.

## 7. Files

| File | What it is |
|---|---|
| `disc_campbell.py` | Writes and runs all Abaqus jobs (`abaqus python disc_campbell.py`), reads the .odb, sorts the modes, writes the logs and tables |
| `disc_theory.py` | Closed-form disc stresses and the Rayleigh-Ritz frequencies of the spinning plate (numpy) |
| `run_L24_TEST.bat`, `run_L24.bat` | TEST (mesh M, 3 speeds) and full run (3 meshes, 8 speeds, NLGEOM=NO run) |
| `export_L24_modes.py`, `run_L24_export_modes.bat` | Exports the mode shapes (U3) of mesh M at 0 and 9000 rpm |
| `make_L24_charts.py`, `make_L24_modes.py` | Charts, the critical-speed table and the mode-shape pictures |
| `results_L24/` | Logs, `L24_freq_<job>.csv`, `L24_stress_<job>.csv` |
| `figures/` | Charts, `L24_critical_speeds.csv` |
| `calculix_check/` | Exact Bessel check of the Ritz solution and the CalculiX pre-checks |

## 8. What AI did and what I did

The input generator, the hand solutions, the CalculiX checks and the charts were written with an AI assistant
(Claude). I chose the checks, ran every analysis on my laptop and checked every number and picture.

## 9. References

1. Timoshenko, S. P. and Goodier, J. N., *Theory of Elasticity*, 3rd ed., McGraw-Hill, 1970 – rotating discs of
   uniform thickness.
2. Lamb, H. and Southwell, R. V., "The vibrations of a spinning disk", *Proc. R. Soc. London A* 99 (1921) 272–280 –
   frequency of a spinning disc, f² = f₀² + B Ω².

*Author: Amer Riaz Ghazi – mechanical engineer, PhD researcher in nonlinear finite element simulation.*
