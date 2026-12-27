# -*- coding: utf-8 -*-
"""Reads the ANSYS results of the rotor runs. The whirl frequencies come from the tables "COMPLEX FREQUENCY (HERTZ)" in the .out files."""
import re, numpy as np
SPD = [0, 1000] + list(range(10000, 100001, 10000))


def whirl(path, solid=False, num=5):
    """rpm, one row per spin speed. Solid model: the two modes that do not depend on the speed (twisting) are left out."""
    T = []; on = False
    for l in open(path, errors='ignore'):
        if 'COMPLEX FREQUENCY (HERTZ)' in l: T.append([]); on = True
        elif on and re.match(r'\s+\d+\s+\S+\s+\S+\s+j', l):
            f = float(l.split()[2]); T[-1].append(f) if f > 0 else None
        elif on and T[-1] and l.strip(): on = False
    T = [np.array(sorted(t)) for t in T]
    if solid: T = [t[np.array([min(abs(q - t0).min()/t0 for q in [T[-1], T[0]]) >= 0 and max(abs(q - t0).min()/t0 for q in (T[-1], T[0])) > 1e-5 for t0 in t])] for t in T]
    return np.array([t[:num] for t in T])*60


def critical(S, W):
    """spin speeds where a whirl line crosses the line 'once per turn'"""
    out = []
    for j in range(W.shape[1]):
        d = W[:, j] - S
        for i in np.where(d[:-1]*d[1:] < 0)[0]: out.append(S[i] + (S[i+1] - S[i])*d[i]/(d[i] - d[i+1]))
    return np.sort(out)
