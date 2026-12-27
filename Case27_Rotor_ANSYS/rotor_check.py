# -*- coding: utf-8 -*-
"""Own rotor solver (Python, Timoshenko beams with rotary inertia and gyroscopic effect), used to check the ANSYS models.
Rotor of Nelson & McVaugh (1976), data as listed in the ANSYS Verification Manual, case VM254."""
import numpy as np, scipy.linalg as sl
cm = .01
E, RHO, NU = 2.078e11, 7806., .3
# start of each piece (cm), inner and outer diameter (cm)
SEC = [(0., 0, 1.02), (1.27, 0, 2.04), (5.08, 0, 1.52), (7.62, 0, 4.06), (8.89, 0, 4.06), (10.16, 0, 6.60), (10.67, 3.04, 6.60), (11.43, 3.56, 5.08), (12.70, 0, 5.08), (13.46, 0, 2.54), (16.51, 0, 2.54),
       (19.05, 0, 3.04), (22.86, 0, 3.04), (26.67, 0, 2.54), (28.70, 0, 2.54), (30.48, 0, 7.62), (31.50, 0, 4.06), (34.54, 3.04, 4.06)]
END = 35.5
DISK = dict(z=8.89, m=1.401, Ip=.002, Id=.00136); BEAR = (16.51, 28.70)
K = np.array([[3.503e7, -8.756e6], [-8.756e6, 3.503e7]])


def build(nsub=3, shear=True, K=K, C=None):
    zs = [s[0] for s in SEC] + [END]; nodes = [0.]; el = []
    for i, (z, di, do) in enumerate(SEC):
        for j in range(nsub): el.append((len(nodes) - 1, di * cm, do * cm, (zs[i + 1] - z) / nsub * cm)); nodes.append(z + (zs[i + 1] - z) * (j + 1) / nsub)
    n = len(nodes); M = np.zeros((4*n, 4*n)); G = M.copy(); S = M.copy(); D = M.copy()          # per node: x, y, tx, ty (tx: slope dx/dz, ty: slope dy/dz)
    for i, di, do, L in el:
        A = np.pi/4*(do**2 - di**2); I = np.pi/64*(do**4 - di**4); m = di/do; ks = 6*(1+NU)*(1+m*m)**2/((7+6*NU)*(1+m*m)**2 + (20+12*NU)*m*m); f = 12*E*I/(ks*A*E/2/(1+NU)*L*L) if shear else 0.
        k = E*I/L**3/(1+f)*np.array([[12, 6*L, -12, 6*L], [6*L, (4+f)*L*L, -6*L, (2-f)*L*L], [-12, -6*L, 12, -6*L], [6*L, (2-f)*L*L, -6*L, (4+f)*L*L]])
        s, w = np.polynomial.legendre.leggauss(5); s, w = (s+1)/2, w/2; mt = mr = 0
        for a, b in zip(s, w):
            N = np.array([1-3*a**2+2*a**3+f*(1-a), L*(a-2*a**2+a**3+f/2*(a-a*a)), 3*a**2-2*a**3+f*a, L*(-a**2+a**3+f/2*(a*a-a))])/(1+f)
            R = np.array([(6*a*a-6*a)/L, 1-4*a+3*a*a+f*(1-a), (6*a-6*a*a)/L, -2*a+3*a*a+f*a])/(1+f); mt = mt + b*L*np.outer(N, N); mr = mr + b*L*np.outer(R, R)
        X, Y = [4*i, 4*i+2, 4*i+4, 4*i+6], [4*i+1, 4*i+3, 4*i+5, 4*i+7]
        for d in (X, Y): S[np.ix_(d, d)] += k; M[np.ix_(d, d)] += RHO*A*mt + RHO*I*mr
        G[np.ix_(X, Y)] += 2*RHO*I*mr; G[np.ix_(Y, X)] -= 2*RHO*I*mr
    z = np.array(nodes); d = int(np.argmin(abs(z - DISK['z']))); 
    for a in (0, 1): M[4*d+a, 4*d+a] += DISK['m']; M[4*d+2+a, 4*d+2+a] += DISK['Id']
    G[4*d+2, 4*d+3] += DISK['Ip']; G[4*d+3, 4*d+2] -= DISK['Ip']; b = [int(np.argmin(abs(z - v))) for v in BEAR]
    for q in b:
        S[4*q:4*q+2, 4*q:4*q+2] += K
        if C is not None: D[4*q:4*q+2, 4*q:4*q+2] += C
    return z, M, G, D, S, d, b


def whirl(P, rpm, num=6):
    """natural (whirl) speeds in rpm at a spin speed, with +1 forward / -1 backward"""
    z, M, G, D, S = P[:5]; n = len(M); W = rpm*np.pi/30; Mi = np.linalg.inv(M)
    A = np.block([[np.zeros((n, n)), np.eye(n)], [-Mi @ S, -Mi @ (D + W*G)]]); l, v = np.linalg.eig(A); k = np.where(l.imag > 1)[0]; k = k[np.argsort(l[k].imag)][:num]; out = []
    for i in k: u, w = v[0:n:4, i], v[1:n:4, i]; out.append((l[i].imag*30/np.pi, int(np.sign(np.sum(np.imag(np.conj(u)*w)) * -1 or 1)), -l[i].real/abs(l[i])))
    return out


def critical(P, num=5):
    """spin speeds where a whirl speed equals the spin speed (once per turn): direct eigenvalue problem, rotor undamped"""
    z, M, G, D, S = P[:5]; n = len(M); H = -M.astype(complex); w = sl.eig(np.block([[np.zeros_like(S), np.eye(n)], [S, np.zeros_like(S)]]), np.block([[np.eye(n), np.zeros_like(S)], [np.zeros_like(S), M - 1j*G*1.]]), right=False)
    w = np.sort(np.unique(np.round(w[(abs(w.imag) < 1e-3*abs(w)) & (w.real > 1)].real*30/np.pi, 2))); return w[:num]


if __name__ == '__main__':
    P = build(); print('nodes', len(P[0]), 'mass', P[1][0::4, 0::4].sum() if 0 else None)
    for sh in (False, True):
        P = build(1,shear=sh); print('shear' if sh else 'no shear', [tuple(round(x, 3) for x in v) for v in whirl(P, 0)]); print(' 100000 rpm', [tuple(round(x, 3) for x in v) for v in whirl(P, 1e5)])
        # critical speeds by bisection on the Campbell lines
        rp = np.arange(2000, 100001, 1000.); T = np.array([[v[0] for v in whirl(P, r, 6)] for r in rp]); cr = []
        for j in range(6):
            q = T[:, j] - rp; s = np.where(q[:-1]*q[1:] < 0)[0]
            for i in s: cr.append(rp[i] + 1000*q[i]/(q[i]-q[i+1]))
        print(' critical', np.round(sorted(cr)))
