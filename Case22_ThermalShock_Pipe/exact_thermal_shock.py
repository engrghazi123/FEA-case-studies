# -*- coding: utf-8 -*-
"""
Case 22 (S21) - EXACT solution for the thermal shock in thermal_shock_pipe.py (independent of Abaqus).

Temperature: hollow cylinder a < r < b, uniform T0 at t = 0, inside held at TS for t > 0, outside insulated.
  theta = (T - TS) / (T0 - TS) = sum_n C_n R_n(r) exp(-kappa lam_n^2 t),
  R_n(r) = J0(lam r) Y1(lam b) - Y0(lam r) J1(lam b)   (dR/dr = 0 at r = b),   R_n(a) = 0 gives lam_n,
  C_n = int_a^b r R_n dr / int_a^b r R_n^2 dr   (Carslaw & Jaeger, Conduction of Heat in Solids, 2nd ed. 1959, Ch. 13).
Stresses for that temperature (dT = T - T0), long cylinder with free ends (Timoshenko & Goodier, Theory of
Elasticity, 3rd ed., Sec. 151):
  s_r = E alpha / ((1-nu) r^2) [ (r^2 - a^2)/(b^2 - a^2) I(b) - I(r) ]
  s_t = E alpha / ((1-nu) r^2) [ (r^2 + a^2)/(b^2 - a^2) I(b) + I(r) - dT r^2 ]
  s_z = E alpha / (1-nu) [ 2 I(b)/(b^2 - a^2) - dT ],        I(r) = int_a^r dT r dr
Run: python exact_thermal_shock.py  (numpy, scipy)  -> results_shock/exact_fields.csv
"""
from __future__ import print_function
import os
import numpy as np
from scipy.special import j0, j1, y0, y1
from scipy.optimize import brentq
from scipy.integrate import quad, cumulative_trapezoid

A_IN, B_OUT = 150.0, 190.0
E_MOD, NU, ALPHA = 200000.0, 0.3, 12.5e-6
KAPPA = 45.0 / (7.85e-9 * 480.0e6)          # mm^2/s
T0, TS = 300.0, 20.0
TIMES = [0.1, 0.2, 0.5, 1.0, 2.0, 5.0, 10.0, 20.0, 50.0, 100.0, 200.0, 400.0, 600.0]
N_TERMS = 400


def R(lam, r):
    return j0(lam * r) * y1(lam * B_OUT) - y0(lam * r) * j1(lam * B_OUT)


def eigenvalues(n):
    lams = []
    x = 1e-6
    dx = 0.02 / (B_OUT - A_IN)                  # scan in small steps, refine each sign change
    f_prev = R(x, A_IN)
    while len(lams) < n:
        x2 = x + dx
        f2 = R(x2, A_IN)
        if f_prev * f2 < 0:
            lams.append(brentq(lambda l: R(l, A_IN), x, x2, xtol=1e-14))
        x, f_prev = x2, f2
    return np.array(lams)


def solve():
    lams = eigenvalues(N_TERMS)
    C = []
    for l in lams:
        num = quad(lambda r: r * R(l, r), A_IN, B_OUT, limit=400)[0]
        den = quad(lambda r: r * R(l, r) ** 2, A_IN, B_OUT, limit=400)[0]
        C.append(num / den)
    C = np.array(C)
    # radial points: dense near the inside
    r = A_IN + (B_OUT - A_IN) * (np.linspace(0.0, 1.0, 2001) ** 2)
    Rm = np.array([R(l, r) for l in lams])        # n x m
    k = E_MOD * ALPHA / (1.0 - NU)
    rows = []
    for t in TIMES:
        theta = (C[:, None] * Rm * np.exp(-KAPPA * lams[:, None] ** 2 * t)).sum(axis=0)
        theta[0] = 0.0                              # exactly the surface value
        T = TS + (T0 - TS) * theta
        dT = T - T0
        I = cumulative_trapezoid(dT * r, r, initial=0.0)
        Ib = I[-1]
        with np.errstate(divide='ignore', invalid='ignore'):
            sr = k / r ** 2 * ((r ** 2 - A_IN ** 2) / (B_OUT ** 2 - A_IN ** 2) * Ib - I)
            st = k / r ** 2 * ((r ** 2 + A_IN ** 2) / (B_OUT ** 2 - A_IN ** 2) * Ib + I - dT * r ** 2)
        sz = k * (2.0 * Ib / (B_OUT ** 2 - A_IN ** 2) - dT)
        for i in range(len(r)):
            rows.append((t, r[i], T[i], sr[i], sz[i], st[i]))
        print('t %6.1f s: inside T %6.1f C hoop %7.1f MPa axial %7.1f MPa | outside T %6.1f C hoop %7.1f MPa'
              % (t, T[0], st[0], sz[0], T[-1], st[-1]))
    return rows, lams


if __name__ == '__main__':
    out = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'results_shock')
    if not os.path.isdir(out):
        os.makedirs(out)
    rows, lams = solve()
    print('first eigenvalues lam (1/mm):', lams[:3], ' t->0 limit E alpha dT/(1-nu) = %.1f MPa'
          % (E_MOD * ALPHA * (T0 - TS) / (1 - NU)))
    with open(os.path.join(out, 'exact_fields.csv'), 'w') as f:
        f.write('time_s,r_mm,T_C,S_radial_MPa,S_axial_MPa,S_hoop_MPa\n')
        for x in rows:
            f.write('%g,%.5f,%.4f,%.4f,%.4f,%.4f\n' % x)
