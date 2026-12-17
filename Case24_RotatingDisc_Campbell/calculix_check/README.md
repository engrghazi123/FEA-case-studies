# L24 pre-checks done before the Abaqus runs (16 Dec 2026, in Claude's workspace)

| Check | Result |
|---|---|
| Ritz (disc_theory.py) vs exact Bessel solution, hub-clamped / free-rim plate, 0 rpm (`exact_check.py`) | Same to 0.01 % for n = 0–6 (s = 0 and s = 1): n = 0 82.60 Hz, n = 1 76.73, n = 2 102.78, n = 3 201.11, n = 4 348.49, n = 5 534.05, n = 6 755.34 Hz |
| Disc stress formula (disc_theory.py) vs Timoshenko & Goodier form, free bore | Symbolic difference 0 (sympy), equilibrium residual 0 |
| CalculiX 2.21, free disc, 6000 rpm, the same S8R mesh (16 x 96) written by disc_campbell.py (`ccx_FREE_M.inp`) | Radial and hoop stress within 0.76 MPa of the closed form (0.5 % of the peak hoop stress) along the whole radius: mesh, node order and CENTRIF magnitude (omega^2) are right |
| CalculiX, clamped disc, frequencies at 0 / 4500 / 9000 rpm (`ccx_CAMP_M.inp`, 0 rpm with the bore fully fixed) | 0 rpm: 77.3, 83.1, 103.1, 200.8, 347.5, 532.1 Hz vs Ritz 76.7, 82.6, 102.8, 201.1, 348.5, 534.0 (within 0.8 %) |
| Same with NLGEOM static steps | CalculiX stopped ("meanrotmpc: MPC has wrong number of terms") when the rotations of the expanded shell nodes were fixed; with the bore held in u1-u3 only (a hinge, not a clamp) it ran: n = 3 198 -> 247 -> 356 Hz, n = 4 347 -> 392 -> 502 Hz vs Ritz (clamped) 201 -> 250 -> 357 and 348 -> 393 -> 503 Hz. Stress stiffening is reproduced; n = 0-2 are lower because the hinge is softer than a clamp. |

CalculiX expands S8R shells into C3D20R solids, so it is a second, independent element formulation.
