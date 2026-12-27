# -*- coding: utf-8 -*-
"""Check without ANSYS: the same meshes, own small finite element code in Python (scipy). Linear elastic, plane strain, no friction.
The contact pressure is linear between corner nodes of the pinion flank; "pressure only where the gap is closed" is solved exactly (active set)."""
import math, sys, json
import numpy as np, scipy.sparse as sp
from scipy.sparse.linalg import splu
sys.path[:0] = ['..']; import gear_mesh as G
E_, NU = 210000., .3
D = E_ / (1 + NU) / (1 - 2 * NU) * np.array([[1 - NU, NU, 0], [NU, 1 - NU, 0], [0, 0, (1 - 2 * NU) / 2]])
GP = np.array([[1/6, 1/6], [2/3, 1/6], [1/6, 2/3]]); G3, W3 = np.polynomial.legendre.leggauss(3)


def bmat(x, r, s):
    t = 1 - r - s; dr = np.array([1 - 4*t, 4*r - 1, 0, 4*(t - r), 4*s, -4*s]); ds = np.array([1 - 4*t, 0, 4*s - 1, -4*r, 4*r, 4*(t - s)])
    J = np.stack([np.einsum('a,eai->ei', dr, x), np.einsum('a,eai->ei', ds, x)], 1); det = J[:, 0, 0]*J[:, 1, 1] - J[:, 0, 1]*J[:, 1, 0]
    iJ = np.stack([np.stack([J[:, 1, 1], -J[:, 0, 1]], -1), np.stack([-J[:, 1, 0], J[:, 0, 0]], -1)], 1) / det[:, None, None]
    d = np.einsum('eij,ja->eia', iJ, np.stack([dr, ds])); B = np.zeros((len(x), 3, 12)); B[:, 0, ::2] = d[:, 0]; B[:, 1, 1::2] = d[:, 1]; B[:, 2, ::2] = d[:, 1]; B[:, 2, 1::2] = d[:, 0]
    return B, det


class Body:
    def __init__(s, k, m):
        s.m, s.k = m, k; X, E = m['X'], m['E']; n = len(X); s.n = n; x = X[E]; K = 0
        for r, q in GP: B, det = bmat(x, r, q); K = K + np.einsum('eki,kl,elj,e->eij', B, D, B, det / 6)
        dof = np.stack([2*E, 2*E + 1], -1).reshape(len(E), 12); K = sp.csc_matrix((K.ravel(), (np.repeat(dof, 12, 1).ravel(), np.tile(dof, (1, 12)).ravel())), (2*n, 2*n))
        b = m['bore']; fixed = np.r_[2*b, 2*b + 1]; s.free = np.setdiff1d(np.arange(2*n), fixed); s.lu = splu(K[s.free][:, s.free], permc_spec='MMD_AT_PLUS_A', diag_pivot_thresh=0., options=dict(SymmetricMode=True))
        # flank edges per tooth: corner, middle, corner
        ed = np.concatenate([E[:, [0, 3, 1]], E[:, [1, 4, 2]], E[:, [2, 5, 0]]]); s.edge = {}
        for t, f in m['flank'].items(): i = np.isin(ed, f).all(1); s.edge[t] = ed[i]

    def solve(s, F):
        u = np.zeros((2*s.n, F.shape[1])); u[s.free] = s.lu.solve(F[s.free]); return u

    def stress(s, u):
        """corner node stress (xx, yy, xy), mean of the elements round the node"""
        E = s.m['E']; x = s.m['X'][E]; ue = u.reshape(-1, 2)[E].reshape(len(E), 12); S = np.zeros((s.n, 3)); c = np.zeros(s.n)
        for a, (r, q) in enumerate(((0, 0), (1, 0), (0, 1))): B, _ = bmat(x, r, q); np.add.at(S, E[:, a], np.einsum('kl,elj,ej->ek', D, B, ue)); np.add.at(c, E[:, a], 1)
        return S / np.maximum(c, 1)[:, None]


class Pair:
    def __init__(s, ca=0., relief=0., **mesh): s.b = [Body(k, G.mesh(G.Gear(k, ca, relief), **mesh)) for k in (0, 1)]

    def solve(s, g, torque, full=False):
        (a1, a2), _, _ = G.angles(g); p, w = s.b; Xp, Xw = G.rot(p.m['X'], a1), G.rot(w.m['X'], a2) + [0, G.A]; w_n = np.array(torque) * 1000 / G.B / G.RB1
        rows = []                                     # integration points: tooth, corner nodes, shape values, weight, gap, wheel edge, wheel shape
        for t in p.edge:
            ep, ew = p.edge[t], w.edge[-t]; P0, P1, P2 = Xw[ew[:, 0]], Xw[ew[:, 1]], Xw[ew[:, 2]]
            for e in ep:
                x = Xp[e]
                for q, wq in zip(G3, W3):
                    N = np.array([q*(q - 1)/2, 1 - q*q, q*(q + 1)/2]); dN = np.array([q - .5, -2*q, q + .5]); y = N @ x; ty = dN @ x; L = np.hypot(*ty); nn = np.array([ty[1], -ty[0]]) / L     # outward for counter-clockwise triangles
                    a = (P0 - y) @ [nn[1], -nn[0]]; b = (P2 - y) @ [nn[1], -nn[0]]; i = np.where(a * b <= 0)[0]
                    if not len(i): continue
                    best = None
                    for j in i:
                        z = a[j] / (a[j] - b[j]) * 2 - 1
                        for _ in range(3):
                            M = np.array([z*(z - 1)/2, 1 - z*z, z*(z + 1)/2]); dM = np.array([z - .5, -2*z, z + .5]); Y = np.array([P0[j], P1[j], P2[j]]); tt = np.array([nn[1], -nn[0]]); z -= ((M @ Y - y) @ tt) / ((dM @ Y) @ tt)
                        gp = (M @ Y - y) @ nn
                        if abs(gp) < .12 and (best is None or abs(gp) < abs(best[0])): best = (gp, j, M)
                    if best: rows.append((t, e, N, (1 - q)/2, (1 + q)/2, wq*L, best[0], ew[best[1]], best[2], nn))
        full_ar, got = {}, {}                                                       # keep only flank nodes that face the other flank with both of their edges
        for t in p.edge:
            for e in p.edge[t]:
                for v in (e[0], e[2]): full_ar[t, int(v)] = full_ar.get((t, int(v)), 0) + 3
        for r in rows:
            for v in (r[1][0], r[1][2]): got[r[0], int(v)] = got.get((r[0], int(v)), 0) + 1
        good = {v for v in got if got[v] == full_ar[v]}
        nodes = sorted(good); ix = {v: i for i, v in enumerate(nodes)}; m = len(nodes)
        Fp, Fw, g0, ar = np.zeros((2*p.n, m)), np.zeros((2*w.n, m)), np.zeros(m), np.zeros(m)
        R1, R2 = G.rot(np.eye(2), -a1), G.rot(np.eye(2), -a2)                    # back to the axes of each gear
        for t, e, N, h0, h1, wt, gp, ew, Mw, nn in rows:
            n1, n2 = nn @ R1, nn @ R2
            for c, h in ((e[0], h0), (e[2], h1)):
                if (t, int(c)) not in ix: continue
                i = ix[t, int(c)]; g0[i] += h*wt*gp; ar[i] += h*wt
                for v, Nv in zip(e, N): Fp[2*v:2*v + 2, i] -= h*wt*Nv*n1
                for v, Nv in zip(ew, Mw): Fw[2*v:2*v + 2, i] += h*wt*Nv*n2
        Up, Uw = p.solve(Fp), w.solve(Fw); C = Fp.T @ Up + Fw.T @ Uw; C = (C + C.T) / 2
        # pinion turns by th (clockwise): normal closing = arm * th; arm from the force moment
        X = p.m['X']; mom = Fp[::2].T @ -X[:, 1] + Fp[1::2].T @ X[:, 0]          # moment (counter-clockwise positive) of unit pressures on the pinion
        out = []
        for wn in w_n:
            # smallest elastic energy with pressure >= 0 and the wanted moment: start at one node, add the most overlapping node, drop negative ones
            pr = np.zeros(m); act = np.zeros(m, bool); W = wn * G.RB1; k = np.argmin(g0 / ar); act[k] = True; pr[k] = -W / mom[k] * -1 if mom[k] > 0 else W / mom[k]
            for it in range(3000):
                while True:
                    k = np.where(act)[0]; A = np.block([[C[np.ix_(k, k)], -mom[k, None]], [mom[None, k], np.zeros((1, 1))]]); sol = np.linalg.solve(A, np.r_[-g0[k], W]); new = sol[:-1]; th = sol[-1]
                    if (new > 0).all(): pr[:] = 0; pr[k] = new; break
                    old = pr[k]; neg = new <= 0; al = (old[neg] / (old[neg] - new[neg])).min(); mix = old + al * (new - old); pr[:] = 0; pr[k] = np.maximum(mix, 0); act[k[mix <= 1e-9 * abs(mix).max()]] = False
                gap = (g0 + C @ pr - mom * th) / ar; gap[act] = 0; bad = np.where(gap < -1e-9)[0]
                if not len(bad): break
                # add the worst node of each group of neighbours
                act[bad[np.argsort(gap[bad])[:max(1, len(bad) // 3) if it < 25 else 1]]] = True
            assert not len(bad)
            share = {t: float(sum(pr[i]*(-mom[i]) for (tt, _), i in ix.items() if tt == t) / -(wn*G.RB1)) for t in p.edge}; r = dict(g=g, w=wn, th=th, it=it, share=share, pmax={t: max([pr[i] for (tt, _), i in ix.items() if tt == t] or [0]) for t in p.edge})
            us = [Up @ pr, Uw @ pr]
            for k, b in enumerate(s.b):
                S = b.stress(us[k]); c, d = (S[:, 0] + S[:, 1])/2, np.hypot((S[:, 0] - S[:, 1])/2, S[:, 2]); s1 = c + d
                for t in (-1, 0, 1): f = b.m['fillet'][t, 1]; f = f[np.isin(f, b.m['E'][:, :3])]; r['root%d_%d' % (k + 1, t)] = float(s1[f].max())
                if full: r['S%d' % (k + 1)] = S
            if full: r['p'] = [(t, X[v], pr[i]) for (t, v), i in ix.items()]
            out.append(r)
        return out


if __name__ == '__main__':
    P = Pair(h=.12, hr=.25)
    for g in (0., -6.5):
        for r in P.solve(g, (60.8, 239.3)): print({k: (np.round(v, 5) if not isinstance(v, dict) else {a: round(float(b), 3) for a, b in v.items()}) for k, v in r.items()})
