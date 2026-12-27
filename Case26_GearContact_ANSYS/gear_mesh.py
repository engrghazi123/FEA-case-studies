# -*- coding: utf-8 -*-
"""Spur gear pair in 2D: exact involute flank, root fillet cut by a rack tool, small round at the tip edge, optional tip relief (parabola: zero at its start, ca at the tip).
Both gears are complete rings; three tooth pairs have a fine mesh. Triangles with 6 nodes (gmsh).
Each gear is written in its own axes (centre 0,0); the ANSYS input then turns it into the wanted position."""
import math, sys
import numpy as np
M, Z1, Z2, X1, X2, A, B = 4.5, 16, 24, .1817, .1715, 91.5, 14.            # FZG type C
RA1, RA2 = 82.46 / 2, 118.36 / 2
AL = math.radians(20); HF, RHO = 1.25, .38                                 # rack tool (ISO 53 profile A), assumed
TIP = .2                                                                   # round at the tip edge (mm), assumed
BORE = (15., 30.)                                                          # inner radius of the rings, assumed
RB1, RB2 = M * Z1 / 2 * math.cos(AL), M * Z2 / 2 * math.cos(AL)
AW = math.acos((RB1 + RB2) / A); RW1 = A * Z1 / (Z1 + Z2); PB = math.pi * M * math.cos(AL)
inv = lambda a: math.tan(a) - a


class Gear:
    """angles are measured from the middle of tooth 0, which points along +y; side +1 = the flank on the +x side"""
    def __init__(s, k, ca=0., relief=0.):
        s.k = k; s.z, s.x, s.ra, s.rb, s.bore = ((Z1, X1, RA1, RB1, BORE[0]), (Z2, X2, RA2, RB2, BORE[1]))[k]
        s.r = M * s.z / 2; s.ca, s.relief = ca, relief; s.half = (math.pi / 2 + 2 * s.x * math.tan(AL)) / s.z + inv(AL)
        s.xi_a = math.sqrt(s.ra**2 - s.rb**2)
        dc = HF * M - RHO * M; e = math.pi * M / 4 - dc * math.tan(AL) - RHO * M / math.cos(AL); q = dc - s.x * M
        f1 = (q / math.tan(AL) - e) / s.r; ph = np.linspace(-e / s.r, f1, 60); C = np.c_[e + s.r * ph, np.full(60, -q)]
        Q = C + RHO * M * C / np.linalg.norm(C, axis=1)[:, None] + [0, s.r]; c, n = np.cos(ph), np.sin(ph)
        G = np.c_[c * Q[:, 0] - n * Q[:, 1], n * Q[:, 0] + c * Q[:, 1]]      # in the gear axes, tooth space along +y
        s.fil_r = np.hypot(*G.T); s.fil_t = math.pi / s.z - np.arctan2(G[:, 0], G[:, 1])     # angle from the tooth middle
        s.xi_f = math.sqrt(s.fil_r[-1]**2 - s.rb**2)

    def relief_at(s, xi): return s.ca * max(0., (xi - (s.xi_a - s.relief)) / s.relief)**2 if s.ca and s.relief else 0.

    def flank(s, xi, off=0.):
        """point at roll length xi, moved off (mm) into the tooth along the normal; + side of tooth 0"""
        a = math.atan2(xi, s.rb); t = s.half - inv(a); R = math.hypot(xi, s.rb); th = t - a      # direction to the point where the normal touches the base circle
        p = np.array([R * math.sin(t), R * math.cos(t)]); n = np.array([math.cos(th), -math.sin(th)])                       # outward normal
        return p - (off + s.relief_at(xi)) * n

    def outline(s):
        """half tooth (+ side), from the middle of the space to the middle of the tip: lists of points per curve"""
        fil = np.c_[s.fil_r * np.sin(s.fil_t), s.fil_r * np.cos(s.fil_t)]
        lo, hi = s.xi_f, s.xi_a
        g = lambda xi: np.hypot(*s.flank(xi, TIP)) - (s.ra - TIP)
        for _ in range(60): m = (lo + hi) / 2; lo, hi = (m, hi) if g(m) < 0 else (lo, m)
        s.xi_e = lo; cen = s.flank(lo, TIP); xi = np.linspace(s.xi_f, lo, 160); fl = np.array([s.flank(v) for v in xi])
        top = cen / np.hypot(*cen) * s.ra
        return fil, fl, cen, top, xi


def jac(X, E):
    """smallest / largest Jacobian determinant of each 6-node triangle (corners, middles, inside points)"""
    D = []
    for r, q in ((0, 0), (1, 0), (0, 1), (.5, 0), (.5, .5), (0, .5), (1/6, 1/6), (2/3, 1/6), (1/6, 2/3)):
        t = 1 - r - q; dr = np.array([1 - 4*t, 4*r - 1, 0, 4*(t - r), 4*q, -4*q]); ds = np.array([1 - 4*t, 0, 4*q - 1, -4*r, 4*r, 4*(t - q)])
        a, b = np.einsum('a,eai->ei', dr, X[E]), np.einsum('a,eai->ei', ds, X[E]); D.append(a[:, 0]*b[:, 1] - a[:, 1]*b[:, 0])
    D = np.array(D); return D.min(0) / D.max(0)


def rot(P, a): c, n = math.cos(a), math.sin(a); return np.asarray(P) @ np.array([[c, -n], [n, c]])       # turns clockwise by a


def mesh(g, h=.025, hr=.12, hc=2.5, fine=(-1, 0, 1), side=+1, hmid=None):
    """fine teeth: active flank with element size h, their fillets hr; everything else hc"""
    import gmsh
    fil, fl, cen, top, xi = g.outline(); gmsh.initialize(); gmsh.option.setNumber('General.Terminal', 0); G = gmsh.model.geo
    P = lambda p, s=0.: G.addPoint(p[0], p[1], 0, s); O = P((0, 0)); loop = []; tag = {'flank': {}, 'fillet': {}}; big = []; mir = lambda p: np.array([-p[0], p[1]])
    pit = 2 * math.pi / g.z; first = last = None
    for j in range(g.z):
        a = j * pit; T = lambda p: rot(p, a)
        L = []                                                                   # from the - side to the + side (clockwise)
        for sd in (-1, 1):
            S = (lambda p: T(mir(p))) if sd < 0 else T; near = min((j - t) % g.z for t in fine) == 0 or any((j - t) % g.z == 0 for t in fine)
            f = [S(p) for p in fil]; k = [S(p) for p in fl]; c, t = S(cen), S(top); L.append((sd, near, f, k, c, t))
        def pts(q, ends): return [ends[0]] + [P(v) for v in q[1:-1]] + [ends[1]]
        (sd, near, f, k, c, t) = L[0]; root0 = last if last else P(f[0]); first = first or root0
        jn = P(f[-1]); c1 = G.addSpline(pts(f, (root0, jn))); e = P(k[-1]); c2 = G.addSpline(pts(k, (jn, e))); tp = P(t); c3 = G.addCircleArc(e, P(c), tp)
        (sd2, near2, f2, k2, cc, t2) = L[1]; tp2 = P(t2); mid = P(rot((0, g.ra), a)); c4 = G.addCircleArc(tp, O, mid); c5 = G.addCircleArc(mid, O, tp2)
        e2 = P(k2[-1]); c6 = G.addCircleArc(tp2, P(cc), e2); jn2 = P(f2[-1]); c7 = G.addSpline(pts(k2[::-1], (e2, jn2)))
        root1 = first if j == g.z - 1 else P(f2[0]); c8 = G.addSpline(pts(f2[::-1], (jn2, root1))); last = root1
        loop += [c1, c2, c3, c4, c5, c6, c7, c8]; tt = j if j <= g.z // 2 else j - g.z
        tag['flank'][tt, -1] = [c2, c3]; tag['flank'][tt, 1] = [c7, c6]; tag['fillet'][tt, -1] = [c1]; tag['fillet'][tt, 1] = [c8]
    bp = [P((g.bore * math.sin(i * math.pi / 2), g.bore * math.cos(i * math.pi / 2))) for i in range(4)]; bc = [G.addCircleArc(bp[i], O, bp[(i + 1) % 4]) for i in range(4)]
    G.addPlaneSurface([G.addCurveLoop(loop), G.addCurveLoop(bc)], 1); G.synchronize()
    F = gmsh.model.mesh.field; use = []
    def near_field(curves, size, d0, d1, n):
        a = F.add('Distance'); F.setNumbers(a, 'CurvesList', curves); F.setNumber(a, 'Sampling', n); b = F.add('Threshold')
        for k, v in (('InField', a), ('SizeMin', size), ('SizeMax', hc), ('DistMin', d0), ('DistMax', d1)): F.setNumber(b, k, v)
        use.append(b)
    if hmid: near_field(tag['flank'][0, side], hmid, .08, 9, 1500); near_field(sum([tag['flank'][t, side] for t in fine if t], []), h, .08, 9, 800)
    else: near_field(sum([tag['flank'][t, side] for t in fine], []), h, .1, 9, 800)
    near_field(sum([tag['fillet'][t, s] for t in fine for s in (-1, 1)], []), hr, .3, 12, 200)
    near_field(sum([tag['flank'][t, -side] for t in fine], []), .5, .3, 9, 60)
    allf = sum(tag['fillet'].values(), []); near_field(allf, .6, .5, 12, 60)
    m = F.add('Min'); F.setNumbers(m, 'FieldsList', use); F.setAsBackgroundMesh(m)
    for k in ('MeshSizeFromPoints', 'MeshSizeFromCurvature', 'MeshSizeExtendFromBoundary'): gmsh.option.setNumber('Mesh.' + k, 0)
    gmsh.option.setNumber('Mesh.Algorithm', 6); gmsh.model.mesh.generate(2); gmsh.model.mesh.setOrder(2)
    n, x, _ = gmsh.model.mesh.getNodes(); x = x.reshape(-1, 3)[:, :2]; _, en = gmsh.model.mesh.getElementsByType(9); en = en.reshape(-1, 6)
    used = np.unique(en); ix = np.zeros(int(n.max()) + 1, int); ix[used] = np.arange(len(used)); pos = np.zeros((int(n.max()) + 1, 2)); pos[n.astype(int)] = x
    def on(cs): return np.unique(np.concatenate([ix[gmsh.model.mesh.getElementsByType(8, c)[1].astype(int)] for c in cs]))
    out = dict(X=pos[used], E=ix[en.astype(int)], bore=on(bc), flank={t: on(tag['flank'][t, side]) for t in fine}, fillet={(t, s): on(tag['fillet'][t, s]) for t in fine for s in (-1, 1)}, other=on(sum([v for (t, s), v in tag['flank'].items()], [])))
    gmsh.finalize(); X, E = out['X'], out['E']; v = X[E[:, :3]]; d = np.cross(v[:, 1] - v[:, 0], v[:, 2] - v[:, 0]) if 0 else (v[:, 1, 0] - v[:, 0, 0]) * (v[:, 2, 1] - v[:, 0, 1]) - (v[:, 1, 1] - v[:, 0, 1]) * (v[:, 2, 0] - v[:, 0, 0])
    if (d < 0).any(): E[d < 0] = E[d < 0][:, [0, 2, 1, 5, 4, 3]]
    keep = np.unique(np.concatenate(list(out['flank'].values()) + list(out['fillet'].values()))); out['straight'] = 0
    for _ in range(20):                                          # coarse curved elements that are bent too much: put their middle nodes on the straight line
        q = jac(X, E); bad = np.where(q < .25)[0]
        if not len(bad): break
        for a, b, m in ((0, 1, 3), (1, 2, 4), (2, 0, 5)):
            e = E[bad]; e = e[~np.isin(e[:, m], keep)]; X[e[:, m]] = (X[e[:, a]] + X[e[:, b]]) / 2
        out['straight'] += len(bad)
    out['jac'] = float(jac(X, E).min()); assert out['jac'] > .1, out['jac']
    out['area'] = abs(d).sum() / 2; return out


def angles(g):
    """clockwise turn of pinion and wheel (from 'tooth 0 along +y') so that tooth pair 0 touches at distance g (mm) from the pitch point.
    Pinion centre (0,0), wheel centre (0,A). The pinion turns clockwise and pushes with the + side of tooth 0."""
    u = np.array([math.cos(AW), math.sin(AW)]); m = np.array([0, RW1]) + g * u
    xi1 = RW1 * math.sin(AW) + g; xi2 = (A - RW1) * math.sin(AW) - g
    out = []
    for k, (xi, c) in enumerate(((xi1, (0, 0)), (xi2, (0, A)))):
        G = Gear(k); p = G.flank(xi); q = m - c
        out.append(math.atan2(q[0], q[1]) - math.atan2(p[0], p[1]))
    return out, xi1, xi2


def gauge():
    a1, a2 = Gear(0), Gear(1); a1.outline(); a2.outline(); t1, t2 = RW1 * math.sin(AW), (A - RW1) * math.sin(AW)
    return dict(gA=t2 - a2.xi_a, gE=a1.xi_a - t1, gA_round=t2 - a2.xi_e, gE_round=a1.xi_e - t1, eps=(a1.xi_a + a2.xi_a - t1 - t2) / PB, t1=t1, t2=t2)


if __name__ == '__main__':
    print(gauge()); print('alpha_w', math.degrees(AW))
    for k in (0, 1):
        g = Gear(k); f, fl, c, t, xi = g.outline(); print(k, 'join gap', np.linalg.norm(f[-1] - fl[0]), 'root r', g.fil_r.min(), 'form r', g.fil_r[-1], 'tip thickness/2', t[0])
        m = mesh(g, *[float(v) for v in sys.argv[1:]]); print(len(m['X']), len(m['E']), {a: len(b) for a, b in m['flank'].items()}, m['area'])
    print(angles(0.))
