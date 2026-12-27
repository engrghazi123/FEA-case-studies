# -*- coding: utf-8 -*-
"""Hand formulas for the gear pair (load per mm of face width, no load factors K):
contact: Hertz line contact of two cylinders with the involute radii of curvature;
root:    nominal bending stress x stress correction factor (form of ISO 6336-3 method B as printed in IACS UR M56 Rev.4 Corr.2):
         6 hF cos(aFen) / sFn^2 x YS, critical section at the 30 degree tangent, load at the outer point of single tooth contact.
         sFn, hF and the fillet radius are measured on the tooth profile of gear_mesh.py."""
import math
import numpy as np
import gear_mesh as G
E, NU = 210000., .3
u = G.gauge()


def load(T): return T * 1000 / G.B / G.RB1                                   # tooth force along the line of action, N/mm


def hertz(T, g, share=1.):
    r1, r2 = u['t1'] + g, u['t2'] - g; R = r1 * r2 / (r1 + r2); w = load(T) * share
    return math.sqrt(w * E / (2 * (1 - NU**2)) / math.pi / R), 2 * math.sqrt(2 * w * R * 2 * (1 - NU**2) / math.pi / E)      # pressure, full contact width


def root(k, T, g=None):
    """k = 0 pinion, 1 wheel; g = position of the load (default: outer point of single tooth contact)"""
    s = G.Gear(k); s.outline(); P = np.c_[s.fil_r * np.sin(s.fil_t), s.fil_r * np.cos(s.fil_t)]
    d = np.gradient(P, axis=0); ang = np.degrees(np.arctan2(np.abs(d[:, 0]), np.abs(d[:, 1]))); i = int(np.argmin(abs(ang - 30)))
    d2 = np.gradient(d, axis=0); rho = np.hypot(*d[i])**3 / abs(d[i, 0] * d2[i, 1] - d[i, 1] * d2[i, 0])
    if g is None: g = u['gA'] + G.PB if k == 0 else u['gE'] - G.PB
    xi = u['t1'] + g if k == 0 else u['t2'] - g; al = math.atan2(xi, s.rb); a = al - (s.half - G.inv(al))           # force direction against the normal of the tooth middle line
    ye = s.rb / math.cos(a); sF, hF = 2 * P[i, 0], ye - P[i, 1]; L = sF / hF; qs = sF / 2 / rho
    YS = (1.2 + .13 * L) * qs**(1 / (1.21 + 2.3 / L)); nom = 6 * load(T) * math.cos(a) * hF / sF**2
    return dict(g=g, sFn=sF, hF=hF, rhoF=rho, aFen=math.degrees(a), qs=qs, YS=YS, YF=nom * G.B * G.M / (T * 1000 / (G.M * G.Z1 / 2)), nominal=nom, stress=nom * YS)


if __name__ == '__main__':
    print(u, 'base pitch', G.PB)
    for T in (35.3, 60.8, 94.1, 135.3, 183.4, 239.3): print(T, round(load(T), 1), [round(v, 3) for v in hertz(T, 0.)])
    for k in (0, 1): print({a: round(b, 3) for a, b in root(k, 239.3).items()}, 'load at pitch point', round(root(k, 239.3, 0.)['stress'], 1))
    print('Hertz at the inner point of single contact', hertz(239.3, u['gE'] - G.PB)[0])
