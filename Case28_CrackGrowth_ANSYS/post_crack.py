# -*- coding: utf-8 -*-
"""Reads the ANSYS tables of a crack growth job. y in the pictures is measured from the TOP edge, as in the test drawing."""
import json, numpy as np
HT = 48.; HOLES = [(10, 13, 5.), (10, 35, 5.), (28, 14, 4.), (40, 24, 2.), (35, 34, 4.)]; JOBS = dict(CG_A=22.4, CG_B=25.6, CG_C=23.2)


def front(folder, job):
    """per solved step: middle and both faces of the crack front, K at mid thickness, cycles so far"""
    a = np.genfromtxt('%s/%s_front.csv' % (folder, job), delimiter=',', skip_header=1); out = []; N = 0.
    for s in np.unique(a[:, 0]):
        b = a[a[:, 0] == s]
        if len(b) < 3 or not b[:, 2].any(): continue
        b = b[np.argsort(b[:, 4])]; z = b[:, 4]; f = lambda c: np.interp(z.max()/2, z, b[:, c]); N0 = N; N += b[:, 10].max()
        out.append(dict(step=int(s), x=float(f(2)), y=HT-float(f(3)), x0=float(b[0, 2]), x1=float(b[-1, 2]), y0=HT-float(b[0, 3]), y1=HT-float(b[-1, 3]), K1=float(f(5)), K2=float(f(6)), K1mean=float(np.trapezoid(b[:, 5], z)/np.ptp(z)), da=float(f(9)), N=N0, dN=float(b[:, 10].max())))
    return out


def face(folder, job, k):
    n, e = [], []
    for l in open('%s/%s_face%d.csv' % (folder, job, k)):
        (n if l[0] == 'n' else e).append(l[2:].replace(' ', '').rstrip().split(','))
    n = np.array(n, float); e = np.array([[float(v or 0) for v in q[:4]] for q in e]).astype(int); m = np.zeros(max(n[:, 0].max(), e.max()).astype(int)+1, int)-1; m[n[:, 0].astype(int)] = np.arange(len(n))
    q = m[e]; q = q[(q >= 0).sum(1) == 3]; T = np.array([r[r >= 0] for r in q]); u, i = np.unique(T, return_inverse=True); n = n[u]
    return n[:, 1], n[:, 2], n[:, 3], n[:, 4], n[:, 5], n[:, 6], i.reshape(T.shape)            # x, y (ANSYS), ux, uy, von Mises, first principal, triangles


if __name__ == '__main__':
    import sys
    for j in sys.argv[2:]:
        r = front(sys.argv[1], j); print(j, len(r)); own = json.load(open('own_%.1f.json' % JOBS.get(j, 22.4))); ox = np.array([[p['x'], p['y'], p['K1']*900] for p in own if 'x' in p])
        for p in r: print('%2d x %.2f y %.2f (own y %.2f) K1 %.0f mean %.0f (own %.0f) K2 %.0f  front dx %.2f %.2f cycles %.0f' % (p['step'], p['x'], p['y'], np.interp(p['x'], ox[:, 0], ox[:, 1]), p['K1'], p['K1mean'], np.interp(p['x'], ox[:, 0], ox[:, 2]), p['K2'], p['x0']-p['x'], p['x1']-p['x'], p['N']))
        print('own end', own[-1])
