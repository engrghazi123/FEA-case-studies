# -*- coding: utf-8 -*-
"""
Case 19 (S20) - independent check: a BEAM model (Euler-Bernoulli, numpy) of the same tower + monopile with the same
foundations and masses as iea15mw_soil_frequency.py. Bending in one plane (fore-aft); the RNA tilt inertia is included.
Run with any Python 3 with numpy (or "abaqus python"):   python beam_soil_check.py   -> results_soil/beam_frequencies.csv
"""
from __future__ import print_function
import math
import os
import numpy as np
import iea15mw_soil_frequency as S


def beam_freq(found, phi=None, water=False):
    secs = S.sections(found == 'PY')
    segs = []                                     # (z0, z1, I, mass per length, outer radius)
    for (z0, z1, d0, d1, t) in secs:
        n = max(1, int(round((z1 - z0) / 1000.0)))
        for k in range(n):
            a = z0 + (z1 - z0) * k / n
            b = z0 + (z1 - z0) * (k + 1) / n
            d = d0 + (d1 - d0) * (k + 0.5) / n
            r = d / 2.0 - t / 2.0
            mu = S.RHO * 2.0 * math.pi * r * t
            zm = 0.5 * (a + b)
            if water and S.Z_SEABED <= zm <= 0.0:
                mu += 2.0 * S.RHO_W * math.pi * (d / 2.0) ** 2      # added mass (C_a = 1) + water inside
            segs.append((a, b, math.pi * r ** 3 * t, mu))
    z = [segs[0][0]] + [s[1] for s in segs]
    nn = len(z)
    K = np.zeros((2 * nn, 2 * nn))
    M = np.zeros((2 * nn, 2 * nn))
    for e, (a, b, I, mu) in enumerate(segs):
        L = b - a
        k = S.E_MOD * I / L ** 3 * np.array([[12, 6 * L, -12, 6 * L], [6 * L, 4 * L * L, -6 * L, 2 * L * L],
                                             [-12, -6 * L, 12, -6 * L], [6 * L, 2 * L * L, -6 * L, 4 * L * L]])
        m = mu * L / 420.0 * np.array([[156, 22 * L, 54, -13 * L], [22 * L, 4 * L * L, 13 * L, -3 * L * L],
                                       [54, 13 * L, 156, -22 * L], [-13 * L, -3 * L * L, -22 * L, 4 * L * L]])
        ix = [2 * e, 2 * e + 1, 2 * e + 2, 2 * e + 3]
        K[np.ix_(ix, ix)] += k
        M[np.ix_(ix, ix)] += m
        if found == 'PY' and b <= S.Z_SEABED + 1e-6:
            depth = (S.Z_SEABED - 0.5 * (a + b)) / 1000.0
            kk = S.k_py(phi) * depth * L                  # N/mm for this element, half to each node
            K[2 * e, 2 * e] += 0.5 * kk
            K[2 * e + 2, 2 * e + 2] += 0.5 * kk
    M[-2, -2] += S.RNA_MASS_T
    M[-1, -1] += S.RNA_I[1]
    j = int(np.argmin(np.abs(np.array(z) - 15000.0)))
    M[2 * j, 2 * j] += S.TP_MASS_T
    sp = S.nrel_springs()
    if found == 'CLAMP':
        keep = list(range(2, 2 * nn))
    else:
        if found == 'NREL':
            K[0, 0] += sp['kx']
            K[1, 1] += sp['kr']
        keep = list(range(2 * nn))
    K, M = K[np.ix_(keep, keep)], M[np.ix_(keep, keep)]
    ev = np.sort(np.real(np.linalg.eigvals(np.linalg.solve(M, K))))
    ev = ev[ev > 1e-9]
    return [math.sqrt(v) / (2.0 * math.pi) for v in ev[:2]]


if __name__ == '__main__':
    here = os.path.dirname(os.path.abspath(__file__))
    out = os.path.join(here, S.WORK_DIR)
    if not os.path.isdir(out):
        os.makedirs(out)
    rows = []
    for (name, found, phi, water) in S.JOBS:
        f = beam_freq(found, phi, water)
        rows.append((name, '%.4f' % f[0], '%.4f' % f[1]))
        print('%-18s beam f1 = %.4f Hz, f2 = %.4f Hz' % (name, f[0], f[1]))
    with open(os.path.join(out, 'beam_frequencies.csv'), 'w') as fo:
        fo.write('job,beam_f1_Hz,beam_f2_Hz\n')
        for r in rows:
            fo.write(','.join(r) + '\n')
