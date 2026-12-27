# -*- coding: utf-8 -*-
"""Own 2D crack growth (Python): plane stress, 6-node triangles, interaction integral for KI and KII, direction of the largest hoop stress.
Plate with holes 50 x 48 mm (Wagner 2018 tests, drawing in Alshoaibi 2022, Materials 15, 2937). x from the left edge, y from the TOP edge downwards (as H).
python crack2d.py H [step mm]"""
import sys, math, json
import numpy as np, scipy.sparse as sp, scipy.sparse.linalg as sl, gmsh
E, NU, P = 211000., .3, 1.                                     # load 1 N per mm thickness
W, HT = 50., 48.; HOLES = [(10, 13, 5.), (10, 35, 5.), (28, 14, 4.), (40, 24, 2.), (35, 34, 4.)]; NOTCH, A0 = 1.7, 18.   # crack tip 32 mm from the right edge (Table 2)
GP = [(1/6, 1/6), (2/3, 1/6), (1/6, 2/3)]


def mesh(path, H, h=.12):
    gmsh.initialize(); gmsh.option.setNumber('General.Terminal', 0); o = gmsh.model.occ
    n = NOTCH*math.tan(math.radians(60)) if 0 else 1.0; pl = o.addRectangle(0, 0, 0, W, HT)
    cut = [(2, o.addDisk(x, y, 0, r, r)) for x, y, r in HOLES]
    p = [o.addPoint(*q, 0) for q in ((0, H - 2.5), (NOTCH, H - 1.5), (NOTCH, H + 1.5), (0, H + 2.5))]; L = [o.addLine(p[i], p[(i+1) % 4]) for i in range(4)]; cut.append((2, o.addPlaneSurface([o.addCurveLoop(L)])))
    s, _ = o.cut([(2, pl)], cut); pp = [o.addPoint(*q, 0) for q in path]; ln = [(1, o.addLine(a, b)) for a, b in zip(pp[:-1], pp[1:])]
    f, m = o.fragment(s, ln); o.synchronize(); surf = [t for d, t in gmsh.model.getEntities(2)]
    tip = np.array(path[-1]); cr, op = [], []
    for k in range(len(s), len(m)): cr += [t for d, t in m[k] if d == 1]
    cr = sorted(set(cr)); gmsh.model.addPhysicalGroup(2, surf, 1); gmsh.model.addPhysicalGroup(1, cr, 2)
    ends = [t for d, t in gmsh.model.getEntities(0) if np.hypot(*(np.array(gmsh.model.getValue(0, t, []))[:2] - path[0])) < 1e-6]; gmsh.model.addPhysicalGroup(0, ends, 3)
    F = gmsh.model.mesh.field; F.add('MathEval', 1); F.setString(1, 'F', '%g+0.16*Max(0,Sqrt((x-%g)*(x-%g)+(y-%g)*(y-%g))-1.2)' % (h, tip[0], tip[0], tip[1], tip[1])); F.add('Constant', 2) if 0 else None
    F.add('MathEval', 3); F.setString(3, 'F', '1.6'); F.add('Min', 4); F.setNumbers(4, 'FieldsList', [1, 3]); F.setAsBackgroundMesh(4)
    for k in ('MeshSizeFromPoints', 'MeshSizeExtendFromBoundary'): gmsh.option.setNumber('Mesh.' + k, 0)
    gmsh.option.setNumber('Mesh.MeshSizeFromCurvature', 40); gmsh.model.mesh.generate(2); gmsh.model.mesh.setOrder(2)
    q = gmsh.plugin; q.setNumber('Crack', 'Dimension', 1); q.setNumber('Crack', 'PhysicalGroup', 2); q.setNumber('Crack', 'OpenBoundaryPhysicalGroup', 3); q.run('Crack')
    n, x, _ = gmsh.model.mesh.getNodes(); X = np.zeros((int(n.max()) + 1, 2)); X[n.astype(int)] = x.reshape(-1, 3)[:, :2]; T = gmsh.model.mesh.getElementsByType(9)[1].reshape(-1, 6).astype(int); gmsh.finalize()
    u, inv = np.unique(T, return_inverse=True); return X[u], inv.reshape(T.shape)


def dshape(r, s):
    t = 1 - r - s; return np.array([[1-4*t, 4*r-1, 0, 4*(t-r), 4*s, -4*s], [1-4*t, 0, 4*s-1, -4*r, 4*r, 4*(t-s)]])


def solve(X, T):
    v = X[T[:, :3]]; d = (v[:, 1, 0]-v[:, 0, 0])*(v[:, 2, 1]-v[:, 0, 1])-(v[:, 1, 1]-v[:, 0, 1])*(v[:, 2, 0]-v[:, 0, 0]); T = T.copy(); b = d < 0; T[b] = T[b][:, [0, 2, 1, 5, 4, 3]]
    D = E/(1-NU**2)*np.array([[1, NU, 0], [NU, 1, 0], [0, 0, (1-NU)/2]]); ne = len(T); K = np.zeros((ne, 12, 12)); Bs = []
    for r, s in GP:
        dn = dshape(r, s); J = np.einsum('ka,eai->eki', dn, X[T]); det = np.linalg.det(J); g = np.einsum('eik,ka->eia', np.linalg.inv(J), dn); B = np.zeros((ne, 3, 12)); B[:, 0, ::2] = g[:, 0]; B[:, 1, 1::2] = g[:, 1]; B[:, 2, ::2] = g[:, 1]; B[:, 2, 1::2] = g[:, 0]
        K += np.einsum('eji,jk,ekl,e->eil', B, D, B, det/6); Bs.append((g, det/6))
    dof = np.stack([2*T, 2*T+1], 2).reshape(ne, 12); N = 2*len(X); A = sp.csr_matrix((K.ravel(), (np.repeat(dof, 12, 1).ravel(), np.tile(dof, (1, 12)).ravel())), (N, N)); F = np.zeros(N)
    for k, (x, y, r) in enumerate(HOLES[:2]):                    # pins: cosine pressure on the loaded half of the hole
        c = np.where(abs(np.hypot(X[:, 0]-x, X[:, 1]-y) - r) < 1e-6)[0]; a = np.arctan2(X[c, 1]-y, X[c, 0]-x); sg = -1 if k == 0 else 1; w = np.maximum(0, sg*np.sin(a)); o_ = np.argsort(a); c, w, a = c[o_], w[o_], a[o_]
        L = (np.roll(a, -1)-a) % (2*np.pi); L = (L + np.roll(L, 1))/2; q = w*L; F[2*c] += q*np.cos(a); F[2*c+1] += q*np.sin(a); s = F[2*c+1].sum(); F[2*c] *= P/abs(s); F[2*c+1] *= P/abs(s)
    R = [int(np.argmin(np.hypot(X[:, 0]-W, X[:, 1]-0))), int(np.argmin(np.hypot(X[:, 0]-W, X[:, 1]-HT)))]; fix = [2*R[0], 2*R[0]+1, 2*R[1]]; fr = np.setdiff1d(np.arange(N), fix); U = np.zeros(N)
    # the loads of the two pins balance each other; any rest goes to the three support values and must be small
    U[fr] = sl.spsolve(A[fr][:, fr].tocsc(), F[fr]); return T, U.reshape(-1, 2), Bs, D, abs((A@U - F)[fix]).max()


def sif(X, T, U, Bs, D, tip, ang, r0=1.0):
    """interaction integral over the elements around the tip; crack direction ang"""
    c, s = math.cos(ang), math.sin(ang); Q = np.array([[c, s], [-s, c]]); d = np.hypot(*(X - tip).T); q = np.clip((r0*1.4 - d)/(r0*.9), 0, 1); el = np.where((q[T].max(1) > 0) & (q[T].min(1) < 1))[0]; mu = E/2/(1+NU); kap = (3-NU)/(1+NU); out = []
    I = np.zeros(2)
    for (g, w), (r, z) in zip(Bs, GP):
        t = 1-r-z; N = np.array([t*(2*t-1), r*(2*r-1), z*(2*z-1), 4*t*r, 4*r*z, 4*z*t]); xy = (np.einsum('a,eai->ei', N, X[T[el]]) - tip) @ Q.T; G = np.einsum('ij,ejk,lk->eil', Q, np.einsum('eai,eka->eik', U[T[el]], g[el]), Q)      # du_i/dx_k in crack axes
        dq = np.einsum('eka,ea->ek', g[el], q[T[el]]) @ Q.T; e = np.stack([G[:, 0, 0], G[:, 1, 1], G[:, 0, 1]+G[:, 1, 0]], 1); S = e @ D
        R, th = np.hypot(*xy.T), np.arctan2(xy[:, 1], xy[:, 0]); f = 1/np.sqrt(2*np.pi*R)
        for m in (0, 1):
            def au(x, y):
                R, th = np.hypot(x, y), np.arctan2(y, x); k = np.sqrt(R/2/np.pi)/2/mu
                return (k*np.cos(th/2)*(kap-np.cos(th)), k*np.sin(th/2)*(kap-np.cos(th))) if m == 0 else (k*np.sin(th/2)*(kap+2+np.cos(th)), -k*np.cos(th/2)*(kap-2+np.cos(th)))
            h = 1e-6; x, y = xy.T; a = np.array(au(x+h, y)) - np.array(au(x-h, y)); a1 = a/2/h; b = (np.array(au(x, y+h)) - np.array(au(x, y-h)))/2/h
            ea = np.stack([a1[0], b[1], b[0]+a1[1]], 1); Sa = ea @ D; W1 = (S*ea).sum(1); T1 = lambda S, g1: np.stack([S[:, 0]*g1[0]+S[:, 2]*g1[1], S[:, 2]*g1[0]+S[:, 1]*g1[1]], 1)
            v = T1(S, a1) + T1(Sa, (G[:, 0, 0], G[:, 1, 0])); v[:, 0] -= W1; I[m] += np.sum((v*dq).sum(1)*w[el]) * 1.
    return -I*E/2 * np.array([1, 1]) * -1 * -1 if 0 else I*E/2


def kink(k1, k2): return 0. if abs(k2) < 1e-12*abs(k1) else 2*math.atan((k1 - math.copysign(math.sqrt(k1*k1 + 8*k2*k2), k1))/4/k2)


def grow(H, da=.6, nmax=60, x0=None, verbose=1, h=.12):
    path = [(NOTCH, H), (x0 or A0, H)]; ang = 0.; out = []
    for i in range(nmax):
        X, T = mesh(path, H, h); T, U, Bs, D, bal = solve(X, T); tip = np.array(path[-1]); room = min([np.hypot(*(tip-(x, y)))-r for x, y, r in HOLES] + [W-tip[0]]); K = sif(X, T, U, Bs, D, tip, ang, min(1., .55*room, .8*da*max(1, 1 if i else 9)))
        th = kink(*K); out.append(dict(x=tip[0], y=tip[1], K1=K[0], K2=K[1], a=sum(math.dist(a, b) for a, b in zip(path[1:-1], path[2:])), n=len(X), bal=bal))
        if verbose: print('%2d x %.3f y %.3f KI %.3f KII %.4f kink %.2f nodes %d bal %.1e' % (i, *tip, *K, math.degrees(th), len(X), bal), flush=True)
        ang += th; new = tip + da*np.array([math.cos(ang), math.sin(ang)]); 
        if min(np.hypot(*(new-(x, y)))-r for x, y, r in HOLES) < .35 or W - new[0] < 1.5: out.append(dict(end=[float(v) for v in new])); break
        path.append(tuple(new))
    return out


if __name__ == '__main__':
    H = float(sys.argv[1]); json.dump(grow(H, float(sys.argv[2]) if len(sys.argv) > 2 else .6), open('own_%.1f.json' % H, 'w'), default=float)
