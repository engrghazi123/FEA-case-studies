# -*- coding: utf-8 -*-
"""Welded tubular T-joint: structured 20-node brick mesh (quarter model) for ANSYS SOLID186 and CalculiX C3D20R.

Axes: chord axis = z, brace axis = y, saddle in the plane z = 0 (x > 0), crown in the plane x = 0 (z > 0).
Quarter model x >= 0, z >= 0.  Units mm, N, MPa.

  python make_tjoint_mesh.py NAME beta gamma tau WALL WELD REFINE
    WALL = intact : the chord wall runs on under the brace (a normal tubular joint)
           open   : the chord wall inside the brace is cut away (as in the Abaqus models of Case 06)
    WELD = fillet : concave fillet, radius = brace wall t (as in Case 06)
           flat   : flat weld face, leg length t on brace and on chord, all round
Writes NAME.cdb (nodes, elements, components for ANSYS), NAME_ccx.inp (CalculiX) and NAME_lines.csv.
"""
import sys, math, csv
import numpy as np
from scipy.optimize import brentq

D, ALPHA, BRACE_LEN, SIG = 1000.0, 16.0, 3.0, 100.0
FMID, GF = 0.25, 0.55                 # concave fillet: leg position of the block corner, inner block point


def cum(sizes):
    return np.concatenate([[0.0], np.cumsum(sizes)])


def graded(h0, total, n):
    """n intervals, first about h0, constant growth, sum = total; returns the normalised positions 0..1"""
    f = lambda q: h0 * (n if abs(q - 1) < 1e-9 else (q ** n - 1) / (q - 1)) - total
    q = brentq(f, 1.0001, 5.0) if f(1.0001) < 0 else 1.0
    s = cum(q ** np.arange(n))
    return s / s[-1]


def half(v):
    """insert the mid positions (lattice at half steps)"""
    v = np.asarray(v, float)
    o = np.empty(2 * len(v) - 1)
    o[::2] = v; o[1::2] = 0.5 * (v[1:] + v[:-1])
    return o


class Mesh:
    def __init__(self):
        self.key, self.xyz, self.el = {}, [], []

    def node(self, p):
        k = tuple(int(round(c * 2000)) for c in p)          # 0.0005 mm grid + neighbour search
        for a in (0, -1, 1):
            for b in (0, -1, 1):
                for c in (0, -1, 1):
                    q = (k[0] + a, k[1] + b, k[2] + c)
                    if q in self.key:
                        return self.key[q]
        self.xyz.append(p); self.key[k] = len(self.xyz)
        return len(self.xyz)

    def block(self, P):
        """P[i, j, k, 3] at half steps (odd sizes) -> 20-node bricks"""
        ni, nj, nk = [(s - 1) // 2 for s in P.shape[:3]]
        ids = {}
        def g(i, j, k):
            if (i, j, k) not in ids:
                ids[i, j, k] = self.node(P[i, j, k])
            return ids[i, j, k]
        c = [(0, 0, 0), (2, 0, 0), (2, 2, 0), (0, 2, 0), (0, 0, 2), (2, 0, 2), (2, 2, 2), (0, 2, 2),
             (1, 0, 0), (2, 1, 0), (1, 2, 0), (0, 1, 0), (1, 0, 2), (2, 1, 2), (1, 2, 2), (0, 1, 2),
             (0, 0, 1), (2, 0, 1), (2, 2, 1), (0, 2, 1)]
        flip = [4, 5, 6, 7, 0, 1, 2, 3, 12, 13, 14, 15, 8, 9, 10, 11, 16, 17, 18, 19]
        for i in range(ni):
            for j in range(nj):
                for k in range(nk):
                    e = [g(2 * i + a, 2 * j + b, 2 * k + d) for a, b, d in c]
                    X = np.array([self.xyz[n - 1] for n in e[:8]])
                    if np.dot(np.cross(X[1] - X[0], X[3] - X[0]), X[4] - X[0]) < 0:
                        e = [e[m] for m in flip]
                    self.el.append(e)


def build(beta, gamma, tau, wall, weld, ref):
    R = D / 2; T = D / (2 * gamma); r = beta * R; t = tau * T
    Ri, ri = R - T, r - t
    L, H = ALPHA * D / 2, R + BRACE_LEN * 2 * r
    n = lambda k: max(1, int(round(k * ref)))
    nphi = 2 * n(16); m = n(2); nT = n(3); nt = n(3)
    h = t / 4.0 / ref                                       # element length next to the weld toes
    fine = cum(np.full(int(math.ceil(65.0 / h)), h))        # constant size over the read-out zone
    phi = np.linspace(0, math.pi / 2, 2 * nphi + 1)
    yc = lambda rho, p: np.sqrt(R * R - (rho * np.cos(p)) ** 2)
    # ---- weld legs in each section plane phi
    hb, wc, face = np.empty(len(phi)), np.empty(len(phi)), []
    for q, p in enumerate(phi):
        arc = lambda x: np.concatenate([[0], np.cumsum(np.hypot(np.diff(x), np.diff(yc(x, p))))])
        if weld == 'flat':
            x = np.linspace(r, r + 2 * t, 4001)
            wc[q] = np.interp(t, arc(x), x) - r; hb[q] = t
            A, B = np.array([r, yc(r, p) + t]), np.array([r + wc[q], yc(r + wc[q], p)])
            s = np.linspace(0, 1, 2 * m + 1)[:, None]
            face.append(A + s * (B - A))
        else:                                               # rolling circle, radius t, tangent to both surfaces
            x = np.linspace(r, r + 4 * t, 40001); y = yc(x, p); cx = r + t
            f = lambda y0: np.hypot(x - cx, y - y0).min() - t
            y0 = brentq(f, yc(cx, p) + 0.3 * t, yc(cx, p) + 4 * t)
            xc = x[np.hypot(x - cx, y - y0).argmin()]
            wc[q] = xc - r; hb[q] = y0 - yc(r, p)
            a1 = math.atan2(yc(xc, p) - y0, xc - cx); a1 = a1 if a1 < 0 else a1 - 2 * math.pi
            a = np.linspace(-math.pi, a1, 2 * m + 1)
            F = np.stack([cx + t * np.cos(a), y0 + t * np.sin(a)], 1)
            F[0] = [r, y0]; F[-1] = [xc, yc(xc, p)]
            face.append(F)
    face = np.array(face)
    # position of the element corners along the two weld legs (0 = root, 1 = toe), per section plane
    fmid = 0.5 if weld == 'flat' else FMID
    frac = half(np.concatenate([np.linspace(0, fmid, m + 1), np.linspace(fmid, 1, m + 1)[1:]]))
    M = Mesh()
    tau_l = half(np.linspace(0, 1, nT + 1))
    lam_len = t + wc.max() + 60.0

    def chord(s, z, lam):
        """points through the wall below the outer-surface point (s = R theta, z); last index = through thickness"""
        th = s / R
        xo, yo = R * np.sin(th), R * np.cos(th)
        xi = (1 - lam) * xo + lam * Ri * np.sin(th)
        yi = np.where(lam >= 1, Ri * np.cos(th), np.sqrt(np.maximum(Ri ** 2 - xi ** 2, 0)))
        tl = tau_l
        return np.stack([xo[..., None] * (1 - tl) + xi[..., None] * tl, yo[..., None] * (1 - tl) + yi[..., None] * tl,
                         np.repeat(z[..., None], len(tl), -1)], -1)

    def chord_rho(rho):                                     # rho[a, phi]
        x, z = rho * np.cos(phi), rho * np.sin(phi)
        l = np.clip((rho - ri) / lam_len, 0, 1); l = l * l * (3 - 2 * l)
        return chord(R * np.arcsin(x / R), z, l)
    one = np.ones_like(phi)
    # chord under the brace wall and under the weld
    M.block(chord_rho(ri + half(np.linspace(0, 1, nt + 1))[:, None] * t * one))
    M.block(chord_rho(r + frac[:, None] * wc[None, :]))
    # chord wall inside the brace: ring + square core
    if wall == 'intact':
        a = 0.45 * ri; nh = nphi // 2; u = half(np.linspace(0, 1, nh + 1))
        cx_ = np.concatenate([np.full(len(u), a), a * (1 - u[1:])]); cz_ = np.concatenate([a * u, np.full(len(u) - 1, a)])
        g = half(1 - graded(1.4 * t / nt, ri * 0.5, n(6))[::-1])          # small next to the brace
        xx = cx_ + g[:, None] * (ri * np.cos(phi) - cx_); zz = cz_ + g[:, None] * (ri * np.sin(phi) - cz_)
        M.block(chord(R * np.arcsin(xx / R), zz, np.zeros_like(xx)))
        X, Z = np.meshgrid(a * u, a * u, indexing='ij')
        M.block(chord(R * np.arcsin(X / R), Z, np.zeros_like(X)))
    # chord outside the weld toe: rings out to a rectangle in the unrolled surface (s, z)
    S1, Z1, nh = 1.30 * R, 1.30 * R, nphi // 2
    rt = r + wc; s0, z0 = R * np.arcsin(rt * np.cos(phi) / R), rt * np.sin(phi)
    u = half(np.linspace(0, 1, nh + 1))
    sq = np.concatenate([np.full(len(u), S1), S1 * (1 - u[1:])]); zq = np.concatenate([Z1 * u, np.full(len(u) - 1, Z1)])
    dist = np.hypot(sq - s0, zq - z0); nr = n(8)
    g = graded(1.15 * h, 1.0 * (dist.min() - fine[-1]), nr)
    dd = np.concatenate([np.repeat(half(fine)[:, None], len(phi), 1), fine[-1] + half(g)[1:, None] * (dist - fine[-1])])
    e = dd / dist
    ss, zz = s0 + e * (sq - s0), z0 + e * (zq - z0)
    l0 = np.clip((rt - ri) / lam_len, 0, 1)
    l = np.clip(l0 + dd / lam_len, 0, 1); l = l * l * (3 - 2 * l)
    M.block(chord(ss, zz, l))
    # rest of the chord: below, beyond, corner
    sb = half(S1 + (math.pi * R - S1) * np.linspace(0, 1, n(8) + 1))
    zb = half(Z1 + (L / 2 - Z1) * graded(80.0 / ref, L / 2 - Z1, n(12)))
    for a_, b_ in ((sb, Z1 * u), (S1 * u, zb), (sb, zb)):
        A, B = np.meshgrid(a_, b_, indexing='ij'); M.block(chord(A, B, np.ones_like(A)))
    # ---- brace wall: rho from ri to r, height above the chord surface
    rr = ri + half(np.linspace(0, 1, nt + 1)) * t
    base = yc(r, phi); top = H - base - hb - fine[-1]
    g = graded(1.15 * h, top.min(), n(14))
    lev = np.concatenate([frac[:, None] * hb, hb + half(fine)[1:, None] * one,
                          hb + fine[-1] + half(g)[1:, None] * top])     # height above base(phi)
    P = np.empty((len(rr), len(phi), len(lev), 3))
    for i, q in enumerate(rr):
        fade = np.clip(1 - lev / 150.0, 0, 1)
        P[i, :, :, 0] = (q * np.cos(phi))[:, None]; P[i, :, :, 2] = (q * np.sin(phi))[:, None]
        P[i, :, :, 1] = (base + lev + fade * (yc(q, phi) - base)).T
    M.block(P)
    # ---- weld: triangle split into three 4-sided blocks (straight weld surface between element corners)
    def tri(A, B, C):                                       # A corner (root), AB on brace, AC on chord, BC = face
        def ip(Pt, k):                                      # points at half steps on an edge with 2m elements
            return Pt[k]
        G = (A[0] + A[-1] + B[-1]) / 3.0 if weld == 'flat' else A[0] + GF * (C[2 * m] - A[0]); mid = 2 * m; N = 2 * m + 1   # half-step index of the edge middle
        out = []
        lin = lambda p, q: p + np.linspace(0, 1, N)[:, None] * (q - p)
        def quad(e1, e2, e3, e4):                           # Coons patch: e1(u,0) e2(u,1) e3(0,v) e4(1,v)
            U, V = [w[..., None] for w in np.meshgrid(np.linspace(0, 1, N), np.linspace(0, 1, N), indexing='ij')]
            return ((1 - V) * e1[:, None] + V * e2[:, None] + (1 - U) * e3[None] + U * e4[None]
                    - (1 - U) * (1 - V) * e1[0] - U * (1 - V) * e1[-1] - (1 - U) * V * e2[0] - U * V * e2[-1])
        ab, ac, bc = A, B, C                                # each (4m+1, 2)
        mb, mc, mf = ab[mid], ac[mid], bc[mid]
        out.append(quad(ab[:mid + 1], lin(mc, G), ac[:mid + 1], lin(mb, G)))
        out.append(quad(ab[mid:], lin(G, mf), lin(mb, G), bc[:mid + 1]))
        out.append(quad(ac[mid:], lin(G, mf), lin(mc, G), bc[::-1][:mid + 1]))
        return out
    blocks = [[], [], []]
    for q, p in enumerate(phi):
        hh = frac
        AB = np.stack([np.full(len(hh), r), base[q] + hh * hb[q]], 1)
        x = r + hh * wc[q]; AC = np.stack([x, yc(x, p)], 1)
        F = np.stack([half(face[q][:, 0]), half(face[q][:, 1])], 1)
        for k, bl in enumerate(tri(AB, AC, F)):
            blocks[k].append(np.stack([bl[..., 0] * math.cos(p), bl[..., 1], bl[..., 0] * math.sin(p)], -1))
    for b in blocks:
        M.block(np.array(b))
    xyz = np.array(M.xyz); el = np.array(M.el)
    info = dict(R=R, T=T, r=r, t=t, Ri=Ri, ri=ri, L=L, H=H, wc_sad=wc[0], wc_cr=wc[-1], hb_sad=hb[0], hb_cr=hb[-1],
                h=h, rm=r - t / 2, Rm=R - T / 2)
    # read-out lines: (node, distance from weld toe) on the outer surface
    x, y, z = xyz.T; tol = 1e-3; lines = {}
    dc, db = np.hypot(x, y), np.hypot(x, z)
    def pick(mask, d):
        i = np.where(mask & (d > -tol) & (d < 63.0))[0]; i = i[np.argsort(d[i])]
        return [(int(k) + 1, float(max(d[k], 0))) for k in i]
    ts = R * (np.arctan2(x, y)) - R * math.asin((r + wc[0]) / R)
    lines['chord_saddle'] = pick((abs(z) < tol) & (abs(dc - R) < tol) & (y > 0), ts)
    lines['chord_crown'] = pick((abs(x) < tol) & (abs(dc - R) < tol) & (y > 0), z - r - wc[-1])
    lines['brace_saddle'] = pick((abs(z) < tol) & (abs(db - r) < tol) & (y > 0) & (x > 0), y - base[0] - hb[0])
    lines['brace_crown'] = pick((abs(x) < tol) & (abs(db - r) < tol) & (y > 0) & (z > 0), y - base[-1] - hb[-1])
    return xyz, el, lines, info


def shape_check(xyz, el):
    """smallest / largest Jacobian determinant ratio at the 2x2x2 integration points and at the corners"""
    c = np.array([(-1, -1, -1), (1, -1, -1), (1, 1, -1), (-1, 1, -1), (-1, -1, 1), (1, -1, 1), (1, 1, 1), (-1, 1, 1),
                  (0, -1, -1), (1, 0, -1), (0, 1, -1), (-1, 0, -1), (0, -1, 1), (1, 0, 1), (0, 1, 1), (-1, 0, 1),
                  (-1, -1, 0), (1, -1, 0), (1, 1, 0), (-1, 1, 0)], float)
    def N(p):
        a = 1 + c * p; v = a.prod(1)
        s = np.where(c == 0, 1 - p ** 2, a)
        corner = v * ((c * p).sum(1) - 2) / 8
        return np.where((c == 0).any(1), s.prod(1) / 4, corner)
    def dN(p):
        e = 1e-5
        return np.array([(N(p + e * np.eye(3)[k]) - N(p - e * np.eye(3)[k])) / (2 * e) for k in range(3)])
    X = xyz[el - 1]
    def det(pts):
        return np.array([np.linalg.det(np.einsum('an,enb->eab', dN(p), X)) for p in pts])
    gp = det(c[:8] / math.sqrt(3)); co = det(c[:8]); vol = gp.sum(0)
    return gp.min(0) / gp.max(0), co.min(0) / co.max(0), vol


def write(name, xyz, el, lines, info):
    x, y, z = xyz.T; tol = 1e-3
    sets = {'N_CEND': abs(z - info['L'] / 2) < tol, 'N_SYMX': abs(x) < tol, 'N_SYMZ': abs(z) < tol,
            'N_BTOP': abs(y - info['H']) < tol}
    sets = {k: np.where(v)[0] + 1 for k, v in sets.items()}
    with open(name + '.cdb', 'w', newline='\r\n') as f:
        f.write('/COM,  welded tubular T-joint, quarter model, SOLID186, mm N MPa\n/PREP7\nET,1,186\n')
        f.write('NBLOCK,6,SOLID,%d,%d\n(3i9,6e21.13e3)\n' % (len(xyz), len(xyz)))
        for i, p in enumerate(xyz, 1):
            f.write('%9d%9d%9d' % (i, 0, 0) + ''.join(('%.13E' % (v + 0.0)).replace('E+', 'E+0').replace('E-', 'E-0').rjust(21) for v in p) + '\n')
        f.write('N,R5.3,LOC,       -1,\n')
        f.write('EBLOCK,19,SOLID,%d,%d\n(19i9)\n' % (len(el), len(el)))
        for i, e in enumerate(el, 1):
            f.write(''.join('%9d' % v for v in (1, 1, 1, 1, 0, 0, 0, 0, 20, 0, i)) + ''.join('%9d' % v for v in e[:8]) + '\n')
            f.write(''.join('%9d' % v for v in e[8:]) + '\n')
        f.write('%9d\n' % -1)
        for k, v in sets.items():
            f.write('CMBLOCK,%-8s,NODE,%8d\n(8i10)\n' % (k, len(v)))
            for q in range(0, len(v), 8):
                f.write(''.join('%10d' % w for w in v[q:q + 8]) + '\n')
        f.write('FINISH\n')
    with open(name + '_lines.csv', 'w', newline='') as f:
        w = csv.writer(f); w.writerow(['line', 'node', 'distance_from_toe_mm'])
        for k, v in lines.items():
            for nd, d in v:
                w.writerow([k, nd, '%.5f' % d])
    # CalculiX
    faces = {1: (0, 1, 2, 3), 2: (4, 5, 6, 7), 3: (0, 1, 5, 4), 4: (1, 2, 6, 5), 5: (2, 3, 7, 6), 6: (3, 0, 4, 7)}
    top = set(sets['N_BTOP'].tolist())
    with open(name + '_ccx.inp', 'w') as f:
        f.write('*NODE,NSET=NALL\n' + ''.join('%d,%.10g,%.10g,%.10g\n' % (i, *p) for i, p in enumerate(xyz, 1)))
        f.write('*ELEMENT,TYPE=C3D20R,ELSET=EALL\n')
        for i, e in enumerate(el, 1):
            f.write('%d,' % i + ','.join(map(str, e[:15])) + ',\n' + ','.join(map(str, e[15:])) + '\n')
        for k, v in sets.items():
            f.write('*NSET,NSET=%s\n' % k + '\n'.join('%d,' % w for w in v) + '\n')
        f.write('*MATERIAL,NAME=ST\n*ELASTIC\n210000.,0.3\n*SOLID SECTION,ELSET=EALL,MATERIAL=ST\n')
        f.write('*BOUNDARY\nN_CEND,1,3\nN_SYMX,1\nN_SYMZ,3\n*STEP\n*STATIC\n*DLOAD\n')
        for i, e in enumerate(el, 1):
            for k, fc in faces.items():
                if all(int(e[q]) in top for q in fc):
                    f.write('%d,P%d,%g\n' % (i, k, -SIG))
        f.write('*NODE PRINT,NSET=N_CEND,TOTALS=ONLY\nRF\n*NODE FILE\nU\n*EL FILE\nS\n*END STEP\n')


if __name__ == '__main__':
    name = sys.argv[1]; beta, gamma, tau = map(float, sys.argv[2:5]); wall, weld = sys.argv[5:7]; ref = float(sys.argv[7])
    xyz, el, lines, info = build(beta, gamma, tau, wall, weld, ref)
    g, c, v = shape_check(xyz, el)
    print(name, 'nodes', len(xyz), 'elements', len(el), 'Jacobian ratio min: integration points %.3f, corners %.3f; corners<0.03: %d; volume %.1f'
          % (g.min(), c.min(), (c < 0.03).sum(), v.sum()))
    print({k: round(float(v), 3) for k, v in info.items()}); print({k: len(v) for k, v in lines.items()})
    write(name, xyz, el, lines, info)
