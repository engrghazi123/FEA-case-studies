# -*- coding: utf-8 -*-
"""Satellite equipment bracket: geometry and mesh of 10-node tetrahedra (gmsh), written as ANSYS .cdb (SOLID187).
    python make_bracket_mesh.py NAME tb=8 ts=8 tr=6 wb=0 ws=0 wr=0 size=5
tb, ts, tr = thickness of back plate, shelf and ribs (mm). wb, ws, wr = width of the frame that is left around the
window in the back plate, in the shelf and in the ribs (mm); 0 = no window. size = element size (mm).
Axes: y = away from the satellite panel, z = up, x = across. The back plate lies on the panel (y = 0).
Bracket: material 1. Unit (stiff box with the mass of the equipment, on four pads): material 2."""
import sys, json, math
import numpy as np, gmsh

W, L, H, RC = 140., 130., 120., 4.             # width, shelf length, height, inner fillet radius
UX, UY, UZ, PAD, HP = 100., 100., 100., 7., 3.  # unit size, pad radius and height
M_UNIT = 5.0                                   # kg
BX, RH, RW = 55., 3.3, 6.5                     # bolt position +-x, hole radius (M6), washer radius
PX, PY1, PY2 = 42., 28., 112.                  # unit pads
RHO = 2.81e-9                                  # 7075, t/mm3


def build(name, tb=8., ts=8., tr=6., wb=0., ws=0., wr=0., size=5., write=True):
    g = gmsh; o = g.model.occ
    g.initialize(); g.option.setNumber('General.Terminal', 0); g.model.add(name)
    BZ = (ts - 12. - 6., -H + ts + 11.)        # bolt heights
    box = lambda x0, x1, y0, y1, z0, z1: (3, o.addBox(x0, y0, z0, x1 - x0, y1 - y0, z1 - z0))
    top, bot = ts, ts - H
    parts = [box(-W/2, W/2, 0, tb, bot, top), box(-W/2, W/2, 0, L, 0, ts)]
    xr = [(-W/2 + 27., -W/2 + 27. + tr), (W/2 - 27. - tr, W/2 - 27.)]      # ribs, inside the bolt rows

    def poly(pts, x0, dx, r=0.):
        """prism with rounded corners in the y-z plane"""
        n = len(pts); P = np.array(pts); segs = []
        for i in range(n):
            a, b, c = P[i - 1], P[i], P[(i + 1) % n]
            u, v = (a - b)/np.linalg.norm(a - b), (c - b)/np.linalg.norm(c - b)
            t = r/math.tan(math.acos(np.clip(u @ v, -1, 1))/2) if r else 0.
            m = (u + v)/np.linalg.norm(u + v); cen = b + m*math.hypot(t, r)
            segs.append((b + u*t, cen, b + v*t))
        pt = lambda p: o.addPoint(x0, p[0], p[1])
        A = [(pt(s[0]), pt(s[1]), pt(s[2])) if r else (pt(s[0]),)*3 for s in segs]
        lines = []
        for i in range(n):
            if r: lines.append(o.addCircleArc(*A[i]))
            lines.append(o.addLine(A[i][2], A[(i + 1) % n][0]))
        s = o.addPlaneSurface([o.addCurveLoop(lines)])
        return [e for e in o.extrude([(2, s)], dx, 0, 0) if e[0] == 3][0]
    e0 = 10.                                   # height of the rib at its free ends
    tri = [(tb/2, ts/2), (L - 4, ts/2), (L - 4, -e0), (tb + e0, bot + 4), (tb/2, bot + 4)]
    for x0, x1 in xr:
        parts.append(poly(tri, x0, x1 - x0))
    body, _ = o.fuse(parts[:1], parts[1:]); o.synchronize()
    assert len(body) == 1
    # inner fillets where plates meet
    lo, ld = [], []
    for d, c in o.getEntities(1):
        b = o.getBoundingBox(1, c); ax = np.array(b[3:]) - np.array(b[:3]); mid = (np.array(b[3:]) + np.array(b[:3]))/2
        onx = min(abs(mid[0] - v) for p in xr for v in p) < .01
        if ax[0] > 20 and abs(mid[1] - tb) < .01 and abs(mid[2]) < .01: lo.append(c)          # shelf - back plate
        elif onx and ax[2] > 20 and ax[1] < .01 and abs(mid[1] - tb) < .01: lo.append(c)       # rib - back plate
        elif onx and ax[1] > 20 and ax[2] < .01 and abs(mid[2]) < .01: lo.append(c)            # rib - shelf
    body = o.fillet([body[0][1]], lo, [RC]); o.synchronize()
    cut = []
    if wr:                                     # window in each rib: the triangle moved inwards by wr
        y1, z1 = tb + RC + wr*.6, -RC - wr*.6
        dy, dz = (L - 4) - (tb + e0), -e0 - (bot + 4); ln = math.hypot(dy, dz); nrm = np.array([-dz, dy])/ln   # outer edge normal (towards +y,-z is negative)
        p0 = np.array([tb + e0, bot + 4]) + np.array([-dz, dy])/ln*wr
        s = lambda y: p0[1] + (y - p0[0])*dz/dy
        yb = p0[0] + (z1 - p0[1])*dy/dz
        if yb - y1 > 16 and z1 - s(y1) > 16:
            for x0, x1 in xr: cut.append(poly([(y1, s(y1)), (y1, z1), (yb, z1)], x0 - 1, x1 - x0 + 2, 4.))
    def window(a0, a1, b0, b1, plane):
        if a1 - a0 < 12 or b1 - b0 < 12: return
        r = 6. if min(a1 - a0, b1 - b0) > 14 else 5.
        s = o.addRectangle(a0, b0, 0, a1 - a0, b1 - b0, roundedRadius=r)
        if plane == 'shelf':
            v = o.extrude([(2, s)], 0, 0, ts + 2); o.translate(v, 0, 0, -1)
        else:
            v = o.extrude([(2, s)], 0, 0, tb + 2); o.rotate(v, 0, 0, 0, 1, 0, 0, math.pi/2); o.translate(v, 0, tb + 1, 0)
        cut.append([e for e in v if e[0] == 3][0])
    xi = xr[1][0] - RC                         # free width between the ribs
    if ws: window(-xi + ws, xi - ws, tb + RC + ws, L - ws*1.0, 'shelf')
    if wb: window(-xi + wb, xi - wb, bot + wb, -RC - wb, 'back')
    for x in (-BX, BX):
        for z in BZ:
            cut.append((3, o.addCylinder(x, -1, z, 0, tb + 2, 0, RH)))
    body, _ = o.cut([(3, body[0][1])], cut)
    assert len(body) == 1, 'bracket fell apart'
    o.synchronize(); mass = o.getMass(3, body[0][1])*RHO*1000
    # washer area on the panel side, pads and unit
    disc = []
    for x in (-BX, BX):
        for z in BZ:
            c = o.addDisk(x, 0, z, RW, RW, zAxis=[0, 1, 0]); disc.append((2, c))
    pads = [(3, o.addCylinder(x, y, ts, 0, 0, HP, PAD)) for x in (-PX, PX) for y in (PY1, PY2)]
    yc = (PY1 + PY2)/2
    unit = box(-UX/2, UX/2, yc - UY/2, yc + UY/2, ts + HP, ts + HP + UZ)
    allv, mp = o.fragment(body, disc + pads + [unit]); o.synchronize()
    vb = [e[1] for e in mp[0] if e[0] == 3]; vu = sorted({e[1] for m in mp[1:] for e in m if e[0] == 3} - set(vb))
    for d, s in o.getEntities(2):              # throw away loose discs inside the holes
        if len(g.model.getAdjacencies(2, s)[0]) == 0: o.remove([(2, s)])
    o.synchronize()
    pcg = o.addPoint(0, yc, ts + HP + UZ/2); o.synchronize()
    # element size: finer at the fillets and round the holes, coarse in the unit
    fine = [s for d, s in g.model.getEntities(2) if g.model.getType(2, s) != 'Plane' and set(g.model.getAdjacencies(2, s)[0]) & set(vb)]
    big = [v for v in vu if o.getMass(3, v) > 1e5]
    g.model.mesh.embed(0, [pcg], 3, big[0])
    f = g.model.mesh.field
    f.add('Distance', 1); f.setNumbers(1, 'SurfacesList', fine); f.setNumber(1, 'Sampling', 40)
    f.add('Threshold', 2)
    for k, v in (('InField', 1), ('SizeMin', size*.5), ('SizeMax', size), ('DistMin', size*.6), ('DistMax', size*3)): f.setNumber(2, k, v)
    f.add('Constant', 3); f.setNumbers(3, 'VolumesList', big); f.setNumber(3, 'VIn', 25.); f.setNumber(3, 'VOut', 1e3); f.setNumber(3, 'IncludeBoundary', 0)
    f.add('Restrict', 4); f.setNumber(4, 'InField', 2); f.setNumbers(4, 'VolumesList', [v for v in vb + vu if v not in big])
    f.add('Min', 5); f.setNumbers(5, 'FieldsList', [3, 4]); f.setAsBackgroundMesh(5)
    for k in ('MeshSizeExtendFromBoundary', 'MeshSizeFromPoints', 'MeshSizeFromCurvature'): g.option.setNumber('Mesh.' + k, 0)
    g.option.setNumber('Mesh.MeshSizeExtendFromBoundary', 0)
    g.option.setNumber('Mesh.Algorithm3D', 1); g.option.setNumber('Mesh.HighOrderOptimize', 2)
    g.model.mesh.generate(3); g.model.mesh.optimize('Netgen'); g.model.mesh.setOrder(2); g.model.mesh.optimize('HighOrder')
    tags, X, _ = g.model.mesh.getNodes(); X = X.reshape(-1, 3)
    idx = np.zeros(int(tags.max()) + 1, int); idx[tags.astype(int)] = np.arange(len(tags))
    E, M = [], []
    for m, vs in ((1, vb), (2, vu)):
        for v in vs:
            t, _, en = g.model.mesh.getElements(3, v)
            for a, b in zip(t, en):
                if a == 11: E.append(idx[b.astype(int)].reshape(-1, 10)); M += [m]*len(E[-1])
    E = np.vstack(E); M = np.array(M)
    E = E[:, [0, 1, 2, 3, 4, 5, 6, 7, 9, 8]]   # gmsh -> ANSYS / CalculiX order of the last two midside nodes
    used = np.unique(E); new = -np.ones(len(X), int); new[used] = np.arange(len(used)); X = X[used]; E = new[E]
    x, y, z = X.T
    r = np.min([np.hypot(x - a, z - b) for a in (-BX, BX) for b in BZ], axis=0)
    fix = np.where((abs(y) < 1e-6) & (r < RW + 1e-3))[0]
    rp = np.min([np.hypot(x - a, y - b) for a in (-PX, PX) for b in (PY1, PY2)], axis=0)
    nb = np.zeros(len(X), bool); nb[np.unique(E[M == 1])] = True
    corner = np.zeros(len(X), bool); corner[np.unique(E[:, :4])] = True
    chk = np.where(nb & corner & ~((r < RW + 4) & (y < tb + 1)) & ~((rp < PAD + 4) & (z > -1)))[0]
    cg = np.array([0, yc, ts + HP + UZ/2])
    nu = np.zeros(len(X), bool); nu[np.unique(E[M == 2])] = True
    cand = np.where(nu & corner)[0]; ncg = cand[np.argmin(((X[cand] - cg)**2).sum(1))]
    P = X[E[:, :4]]; vol = np.einsum('ij,ij->i', np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0]), P[:, 3] - P[:, 0])/6
    assert vol.min() > 0
    q = min(g.model.mesh.getElementQualities(np.concatenate([g.model.mesh.getElementsByType(11)[0]]), 'minSJ'))
    vu_ = vol[M == 2].sum(); rho2 = M_UNIT/1000/vu_
    g.finalize()
    info = dict(name=name, tb=tb, ts=ts, tr=tr, wb=wb, ws=ws, wr=wr, size=size, nodes=len(X), elements=len(E), mass_kg=round(mass, 4),
                mesh_mass_kg=round(vol[M == 1].sum()*RHO*1000, 4), rho2=rho2, ncg=int(ncg) + 1, cg_offset=float(np.linalg.norm(X[ncg] - cg)), min_scaled_jacobian=float(q), fixed_nodes=len(fix))
    mesh = dict(X=X, E=E, M=M, fix=fix, chk=chk, info=info)
    if write: write_cdb(name, mesh)
    return mesh


def write_cdb(name, m):
    X, E, M = m['X'], m['E'], m['M']; n, ne = len(X), len(E)
    o = ['/COM, Satellite bracket mesh, mm, N, t, MPa', '/PREP7', '/NOPR', 'NUMOFF,NODE,%d' % n, 'NUMOFF,ELEM,%d' % ne, 'ET,1,187',
         'NBLOCK,6,SOLID,%d,%d' % (n, n), '(3i9,6e21.13e3)']
    o += ['%9d%9d%9d%20.13E%20.13E%20.13E' % (i + 1, 0, 0, *p) for i, p in enumerate(X)]
    o = [l.replace('E+', 'E+0').replace('E-', 'E-0') if l[:9].strip().isdigit() else l for l in o]
    o += ['N,R5.3,LOC,       -1,', 'EBLOCK,19,SOLID,%d,%d' % (ne, ne), '(19i9)']
    for i, (e, mt) in enumerate(zip(E, M), 1):
        a = [mt, 1, 1, 1, 0, 0, 0, 0, 10, 0, i] + list(e + 1)
        o += [''.join('%9d' % v for v in a[:19]), ''.join('%9d' % v for v in a[19:])]
    o += ['%9d' % -1]
    for nm, s in (('N_FIX', m['fix']), ('N_CHK', m['chk'])):
        o += ['CMBLOCK,%-8s,NODE,%8d' % (nm, len(s)), '(8i10)'] + [''.join('%10d' % (v + 1) for v in s[k:k + 8]) for k in range(0, len(s), 8)]
    o += ['/GO', 'FINISH']
    open(name + '.cdb', 'w', newline='\r\n').write('\n'.join(o) + '\n')
    json.dump(m['info'], open(name + '_info.json', 'w'), indent=1)


if __name__ == '__main__':
    kw = {k: float(v) for k, v in (a.split('=') for a in sys.argv[2:])}
    print(json.dumps(build(sys.argv[1], **kw)['info']))
