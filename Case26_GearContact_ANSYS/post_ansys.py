# -*- coding: utf-8 -*-
"""Reads the ANSYS tables of one job: contact pressure per tooth pair, load share, root stress, turn of the pinion."""
import sys, math, glob, os
import numpy as np
import gear_mesh as G


def read(job, k, folder='.'):
    return np.genfromtxt('%s/%s_%d.csv' % (folder, job, k), delimiter=',', skip_header=1)


def table(job, folder='.', meshdir='.'):
    m = np.load('%s/%s_mesh.npz' % (meshdir, job)); n1 = int(m['n1']); pos, tq, E, X = m['pos'], m['torque'], m['E'], m['X']; out = []
    corner = np.unique(E[:, :3])
    for i, g in enumerate(pos):
        for j, T in enumerate(tq):
            f = '%s/%s_%d.csv' % (folder, job, i * len(tq) + j + 1)
            if not os.path.exists(f): continue
            a = read(job, i * len(tq) + j + 1, folder); d = np.full((len(X), 8), np.nan); ids = a[:, 0].astype(int) - 1; d[ids] = a[:, 1:]
            r = dict(g=float(g), T=float(T)); w = T * 1000 / G.B / G.RB1; tot = 0
            for t in (-1, 0, 1):
                v = m['fl0_%d' % t]; v = v[np.isin(v, corner)]; v = v[np.argsort(np.hypot(*X[v].T))]; P = X[v]; p = d[v, 7]
                L = np.hypot(*np.diff(P, axis=0).T); c = (P[1:] + P[:-1]) / 2; e = np.diff(P, axis=0) / L[:, None]; nn = np.c_[-e[:, 1], e[:, 0]]      # force on the pinion flank, along the inward normal
                mom = c[:, 0] * nn[:, 1] - c[:, 1] * nn[:, 0]; F = float(np.sum((p[1:] + p[:-1]) / 2 * L * mom) / G.RB1); r['F%d' % t] = abs(F); r['p%d' % t] = float(p.max()); r['Rp%d' % t] = float(np.hypot(*P[p.argmax()])) if p.max() > 0 else np.nan
                for kk in (0, 1): q = m['fi%d_%d' % (kk, t)]; q = q[np.isin(q, corner)]; r['root%d_%d' % (kk + 1, t)] = float(np.nanmax(d[q, 5]))
            r['sum_w'] = sum(r['F%d' % t] for t in (-1, 0, 1)) / w
            b = np.array([q for q in range(n1) if abs(np.hypot(*X[q]) - G.BORE[0]) < 1e-6 and not np.isnan(d[q, 0])]); x, y, ux, uy = d[b, :4].T; r['th'] = float(-np.mean((x * uy - y * ux) / (x * x + y * y)))
            out.append(r)
    return out


if __name__ == '__main__':
    for r in table(sys.argv[1], *(sys.argv[2:])): print({k: round(v, 6 if k == 'th' else 3) for k, v in r.items()})
