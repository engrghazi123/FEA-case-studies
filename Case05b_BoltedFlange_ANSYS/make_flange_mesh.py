# -*- coding: utf-8 -*-
"""Bolted L-flange, half of one bolt segment, solid bolt: 20-node brick mesh (SOLID186) written as an ANSYS .cdb file.
Geometry: Madsen et al. (2017), as in Case 05. Assumed: hole 67 mm, shell length 800 mm, bolt head and nut as
cylinders 95 mm wide (head 40 mm, nut 51 mm high), shank = nominal 64 mm without thread, washer and head/nut in one piece.
usage: python make_flange_mesh.py NAME SIZE_FACTOR [GAP_MM]     (gap: taper, open at the shell side, 0 at the flange tip)
Units mm, N, MPa. Axes: x = radius through the bolt, y = hoop, z = up; flange contact at z = 0. Needs numpy."""
import sys, math, json
import numpy as np

R_OUT, T_S, T_F, A_, B_, NB = 3000.0, 80.0, 180.0, 150.0, 120.0, 140
RB = R_OUT - T_S / 2 - B_                       # 2840, bolt circle
R_IN, R_SH = RB - A_, R_OUT - T_S               # 2690, 2920
TH = math.pi / NB                               # half segment angle
RH, RSK, RHD, RW, TW = 33.5, 32.0, 47.5, 57.5, 10.0      # hole, shank, head, washer radius; washer thickness
H_HEAD, H_NUT, L_SH = 40.0, 51.0, 800.0


def grid(a, b, n):
    return list(np.linspace(a, b, n + 1))


def graded(z0, length, h0, ratio, hmax):
    zs, h = [z0], h0
    while zs[-1] + h < z0 + length - 0.6 * h:
        zs.append(zs[-1] + h)
        h = min(h * ratio, hmax)
    return zs + [z0 + length]


def halves(v):                                  # corner values -> corner + midside values
    out = []
    for a, b in zip(v, v[1:]):
        out += [a, .5 * (a + b)]
    return out + [v[-1]]


class Mesh:
    # corner order of a 20-node brick on the doubled lattice (i, j, k); same order in ANSYS and CalculiX/Abaqus
    C = [(0, 0, 0), (2, 0, 0), (2, 2, 0), (0, 2, 0), (0, 0, 2), (2, 0, 2), (2, 2, 2), (0, 2, 2),
         (1, 0, 0), (2, 1, 0), (1, 2, 0), (0, 1, 0), (1, 0, 2), (2, 1, 2), (1, 2, 2), (0, 1, 2),
         (0, 0, 1), (2, 0, 1), (2, 2, 1), (0, 2, 1)]

    def __init__(self):
        self.ids, self.xyz, self.els, self.part = {}, [], [], []

    def node(self, part, p):
        key = (part,) + tuple(int(round(c * 2e3)) for c in p)
        for dx in (0, 1, -1):                   # round-off at the edge of a rounding cell
            for dy in (0, 1, -1):
                k = (part, key[1] + dx, key[2] + dy, key[3])
                if k in self.ids:
                    return self.ids[k]
        self.xyz.append(p)
        self.ids[key] = len(self.xyz)
        return len(self.xyz)

    def block(self, part, plane, zs, sgn=1.0):
        """plane[i][j] = (x, y) on a doubled lattice; zs = corner heights"""
        zz = halves(zs)
        ni, nj = len(plane) - 1, len(plane[0]) - 1
        for k in range(0, len(zz) - 1, 2):
            for i in range(0, ni, 2):
                for j in range(0, nj, 2):
                    n = [self.node(part, (plane[i + a][j + b][0], plane[i + a][j + b][1], sgn * zz[k + c])) for a, b, c in self.C]
                    X = np.array([self.xyz[m - 1] for m in n[:8]])
                    if np.dot(np.cross(X[1] - X[0], X[3] - X[0]), X[4] - X[0]) < 0:      # keep it right-handed
                        n = [n[q] for q in (4, 5, 6, 7, 0, 1, 2, 3, 12, 13, 14, 15, 8, 9, 10, 11, 16, 17, 18, 19)]
                    self.els.append(n)
                    self.part.append(part)


def build(f, gap=0.0):
    N = lambda n: max(1, int(round(n * f)))
    nA, nT, nR1, nR2, nR3 = N(4), N(10), N(3), N(2), N(3)
    nin, nwall, nz = N(6), N(6), N(10)
    al = math.atan2(65.0, 80.0)
    ang = halves(grid(0, al, nA) + grid(al, math.pi - al, nT)[1:] + grid(math.pi - al, math.pi, nA)[1:])
    na = len(ang)
    iA, iT = 2 * nA, 2 * nA + 2 * nT            # lattice index of the two corners
    pol = lambda r, th: (r * math.cos(th), r * math.sin(th))
    circ = lambda R, q: (RB + R * math.cos(ang[q]), R * math.sin(ang[q]))
    r1, r2 = RB - 80.0, R_SH                    # rectangle round the bolt

    def outer(q):                               # point on the rectangle for angle number q
        if q <= iA:
            return pol(r2, TH * q / iA)
        if q <= iT:
            return pol(r2 + (r1 - r2) * (q - iA) / (iT - iA), TH)
        return pol(r1, TH * (na - 1 - q) / iA)

    def ring(Ra, Rb, n):                        # between two circles
        return [[circ(R, q) for q in range(na)] for R in halves(grid(Ra, Rb, n))]
    toRect = []
    for s in halves(grid(0, 1, nR3)):
        toRect.append([tuple((1 - s) * a + s * b for a, b in zip(circ(RW, q), outer(q))) for q in range(na)])
    rect = lambda ra, rb, n: [[pol(r, TH * j / iA) for j in range(iA + 1)] for r in halves(grid(ra, rb, n))]
    zf = grid(0, T_F, nz)
    zs = graded(T_F, L_SH, T_F / nz * 0.7, 1.2, 60.0 / f)
    m = Mesh()
    for part, sg in (('U', 1.), ('L', -1.)):
        for pl in (ring(RH, RHD, nR1), ring(RHD, RW, nR2), toRect, rect(R_IN, r1, nin), rect(r2, R_OUT, nwall)):
            m.block(part, pl, zf, sg)
        m.block(part, rect(r2, R_OUT, nwall), zs, sg)
    # bolt: square core + rings (32 shank, 33.5 hole edge, 47.5 head, 57.5 washer)
    c = 0.55 * RSK
    core = [[(RB - c + 2 * c * i / (iT - iA), 0.8 * c * j / iA) for j in range(iA + 1)] for i in range(iT - iA + 1)]

    def edge(q):
        if q <= iA:
            return (RB + c, 0.8 * c * q / iA)
        if q <= iT:
            return (RB + c - 2 * c * (q - iA) / (iT - iA), 0.8 * c)
        return (RB - c, 0.8 * c * (na - 1 - q) / iA)
    shell = [[tuple((1 - s) * a + s * b for a, b in zip(edge(q), circ(RSK, q))) for q in range(na)] for s in halves(grid(0, 1, N(3)))]
    nb = max(4, N(9))
    for sg, H in ((1., H_HEAD), (-1., H_NUT)):
        zsh, zw, zh = grid(0, T_F, nb), grid(T_F, T_F + TW, N(1)), grid(T_F + TW, T_F + TW + H, N(3))
        for pl in (core, shell):
            m.block('B', pl, zsh + zw[1:] + zh[1:], sg)
        m.block('B', ring(RSK, RH, 1), zh, sg)
        m.block('B', ring(RH, RHD, nR1), zw + zh[1:], sg)
        m.block('B', ring(RHD, RW, nR2), zw, sg)
    X = np.array(m.xyz)
    P = np.empty(len(X), dtype='U1')
    for e, p in zip(m.els, m.part):
        P[np.array(e) - 1] = p
    X0 = X.copy()                               # positions without the gap: used to pick the node sets
    r = np.hypot(X[:, 0], X[:, 1])
    if gap:
        g = lambda rr: gap * (rr - R_IN) / (R_OUT - R_IN)
        u = P == 'U'
        X[u, 2] += g(r[u])
        s = g(RB + RW)                          # straight bolt: the washer first touches the highest point under it
        b = (P == 'B') & (X0[:, 2] > 0)
        X[b, 2] += np.where(X0[b, 2] <= T_F, X0[b, 2] / T_F * s, s)
    return m, X, X0, P, r


def sets(X0, P, r):
    z, y = X0[:, 2], X0[:, 1]
    th = np.arctan2(y, X0[:, 0])
    d = np.hypot(X0[:, 0] - RB, y)
    e = 1e-2
    w = lambda c: np.nonzero(c)[0] + 1
    F = P != 'B'
    s = {'N_SYM': w(abs(y) < e), 'N_SIDE': w(F & (abs(th - TH) * r < e)),
         'N_BOT': w((P == 'L') & (abs(z + T_F + L_SH) < e)), 'N_TOP': w((P == 'U') & (abs(z - T_F - L_SH) < e)),
         'N_FU': w((P == 'U') & (abs(z) < e)), 'N_FL': w((P == 'L') & (abs(z) < e)),
         'N_SU': w((P == 'U') & (abs(z - T_F) < e) & (d < RW + e)), 'N_SL': w((P == 'L') & (abs(z + T_F) < e) & (d < RW + e)),
         'N_WU': w((P == 'B') & (abs(z - T_F) < e) & (d > RH - e)), 'N_WL': w((P == 'B') & (abs(z + T_F) < e) & (d > RH - e))}
    def near(c, x, zz):
        i = np.nonzero(c)[0]
        return int(i[np.argmin((r[i] - x) ** 2 + y[i] ** 2 + (z[i] - zz) ** 2)]) + 1
    s['pts'] = dict(OUT_U=near(P == 'U', R_OUT, 0), OUT_L=near(P == 'L', R_OUT, 0), IN_U=near(P == 'U', R_IN, 0),
                    IN_L=near(P == 'L', R_IN, 0), TOP=near(P == 'U', R_SH, T_F + L_SH),
                    HEAD=near(P == 'B', RB, T_F + TW + H_HEAD), NUT=near(P == 'B', RB, -T_F - TW - H_NUT))
    return s


def write_cdb(name, m, X, S):
    n, ne = len(X), len(m.els)
    with open(name + '.cdb', 'w', newline='\r\n') as f:
        f.write('/PREP7\nET,1,186\n')
        f.write('NBLOCK,6,SOLID,%9d,%9d\n(3i9,6e21.13e3)\n' % (n, n))
        for i, p in enumerate(X, 1):
            f.write('%9d%9d%9d' % (i, 0, 0) + ''.join(fe(v) for v in p) + '\n')
        f.write('N,R5.3,LOC,       -1,\n')
        f.write('EBLOCK,19,SOLID,%9d,%9d\n(19i9)\n' % (ne, ne))
        mat = {'U': 1, 'L': 1, 'B': 2}
        for i, (e, p) in enumerate(zip(m.els, m.part), 1):
            head = [mat[p], 1, 1, 1, 0, 0, 0, 0, 20, 0, i]
            f.write(''.join('%9d' % v for v in head + e[:8]) + '\n' + ''.join('%9d' % v for v in e[8:]) + '\n')
        f.write('%9d\n' % -1)
        for k, v in S.items():
            if k == 'pts':
                continue
            f.write('CMBLOCK,%-8s,NODE,%8d\n(8i10)\n' % (k, len(v)))
            for i in range(0, len(v), 8):
                f.write(''.join('%10d' % q for q in v[i:i + 8]) + '\n')
        f.write('FINISH\n')


def fe(v):
    s = '%.13E' % v
    a, b = s.split('E')
    return ('%sE%s%03d' % (a, b[0], int(b[1:]))).rjust(21)


if __name__ == '__main__':
    name, f = sys.argv[1], float(sys.argv[2])
    gap = float(sys.argv[3]) if len(sys.argv) > 3 else 0.0
    m, X, X0, P, r = build(f, gap)
    S = sets(X0, P, r)
    write_cdb(name, m, X, S)
    zup = float(X[(P == 'B') & (abs(X0[:, 2] - T_F) < 1e-6), 2].max())      # height of the upper washer face
    json.dump(dict(zup=zup, nodes=len(X), elements=len(m.els), gap=gap, factor=f, **S['pts']), open(name + '_info.json', 'w'))
    print(name, 'nodes', len(X), 'elements', len(m.els), {k: len(v) for k, v in S.items() if k != 'pts'}, S['pts'])
