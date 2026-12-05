# -*- coding: utf-8 -*-
"""
Case 11 (L11) - Nozzle on a cylinder under internal pressure: Abaqus SOLID model against the measured strains of
ORNL thin-shell cylinder-to-cylinder MODEL 2 (Gwaltney, Bolt, Bryson, ORNL-5021, October 1975, US government report).

TEST MODEL (ORNL-5021, Fig. 1, Fig. 2, Table 1; dimensions in inches):
  cylinder and nozzle: outside diameter 10.0, wall 0.10 (d/D = 1, D/t = 100), no fillets, no reinforcement;
  cylinder length 39 (19.5 each side of the nozzle axis), nozzle length 19.5 from the cylinder axis
    (read from Fig. 2 and confirmed by Table 1: the nominal stresses of the force loadings need these lever arms);
  one cylinder end built in (clamped); the free cylinder end and the nozzle end carry heavy loading fixtures that
    keep the end circles plane (here: rigid end plates = kinematic coupling); closed ends -> end thrust p pi r_i^2;
  carbon steel, E = 30e6 psi, nu = 0.3; internal pressure 60 psi; nominal stress p R_m / t = 60 x 4.95 / 0.1 = 2970 psi.
MODEL: half model (symmetric about the longitudinal plane z = 0), quadratic tetrahedra C3D10, fine along the junction
  and along the gauge lines; units inch, lbf, psi (as in the report).
  Axes: cylinder along x (built-in end at x = -19.5), nozzle along y; 0 deg = crown towards the FREE end (+x),
  90 deg = saddle (+z here; the report's 270 deg line is the mirror image, -z).
READ-OUT (as in the report): stresses on the outer and inner surface at the rosette positions, measured from the line
  where the nozzle and cylinder MID-surfaces intersect; components along / across each gauge line, and the in-plane
  principal stresses. Results: results_ornl2/ (ornl2_compare.csv, run_log.txt, pictures).
STAGES: ORNL_STAGE=GEOM (build + mesh + picture) or RUN (default). ORNL_REFINE (default 1; 2 = elements half as big).
RUN: run_ornl2_TEST_laptop.bat, then run_ornl2_laptop.bat.
"""
from __future__ import print_function
import os, math, time, csv
from abaqus import mdb, session
from abaqusConstants import *
from caeModules import *
from driverUtils import executeOnCaeStartup
executeOnCaeStartup()
import mesh
try:
    import builtins as _bi
except ImportError:
    import __builtin__ as _bi
pysum, pymin, pymax, pyabs = _bi.sum, _bi.min, _bi.max, _bi.abs

RO, T = 5.0, 0.10                     # outer radius, wall (cylinder = nozzle)
RI, RM = RO - T, RO - T / 2.0
LC, LN = 19.5, 19.5                   # cylinder half-length, nozzle length from the cylinder axis
E_MOD, NU, P = 30.0e6, 0.3, 60.0
SNOM = P * RM / T                     # 2970 psi
STAGE = os.environ.get('ORNL_STAGE', 'RUN').strip().upper()
REFINE = float(os.environ.get('ORNL_REFINE', '1.0'))
NCPU = int(os.environ.get('ORNL_CPUS', '4'))
H_FINE = 0.035 / REFINE              # element size at the junction and along the gauge lines
H_NEAR = 0.07 / REFINE               # gauge lines further away
H_FAR = 0.35 / REFINE                # far from the junction
NEAR = 2.5                            # fine zone: |x| < RO + NEAR on the cylinder, y < RO + NEAR on the nozzle
WORK = 'results_ornl2' + ('' if REFINE == 1.0 else '_fine%g' % REFINE)
JOB = 'ORNL2_P' + ('' if REFINE == 1.0 else '_fine' + ('%g' % REFINE).replace('.', 'p'))   # no '.' allowed in Abaqus model names
POS = {'*': 0.0, 'A': 0.125, 'B': 0.25, 'C': 0.375, 'D': 0.5, 'E': 0.625, 'F': 1.0, 'G': 1.5, 'H': 2.0, 'J': 3.0,
       'K': 4.0, 'L': 6.0, 'M': 8.0, 'N': 10.95}
HERE = os.getcwd()
MEAS = os.path.join(HERE, 'ornl_model2_measured.csv')


def log(msg):
    print(msg)
    with open('run_log.txt', 'a') as f:
        f.write(msg + '\n')


def tube(m, name, r, length):
    sk = m.ConstrainedSketch(name=name, sheetSize=100.0)
    sk.CircleByCenterPerimeter(center=(0.0, 0.0), point1=(r, 0.0))
    p = m.Part(name=name, dimensionality=THREE_D, type=DEFORMABLE_BODY)
    p.BaseSolidExtrude(sketch=sk, depth=length)
    return p


def build():
    if JOB in mdb.models.keys():
        del mdb.models[JOB]
    m = mdb.Model(name=JOB)
    a = m.rootAssembly
    a.DatumCsysByDefault(CARTESIAN)
    big = 200.0
    # outer solids (cylinder along x, nozzle along y from the cylinder axis), merged, then the two bores cut out
    pc, pn = tube(m, 'C_OUT', RO, 2 * LC), tube(m, 'N_OUT', RO, LN)
    kc, kn = tube(m, 'C_BORE', RI, 2 * LC + 2.0), tube(m, 'N_BORE', RI, LN + 1.0)
    ic = a.Instance(name='C', part=pc, dependent=ON)
    a.rotate(instanceList=('C',), axisPoint=(0, 0, 0), axisDirection=(0, 1, 0), angle=90.0)      # +z -> +x
    a.translate(instanceList=('C',), vector=(-LC, 0, 0))
    i_n = a.Instance(name='N', part=pn, dependent=ON)
    a.rotate(instanceList=('N',), axisPoint=(0, 0, 0), axisDirection=(1, 0, 0), angle=-90.0)     # +z -> +y
    ikc = a.Instance(name='KC', part=kc, dependent=ON)
    a.rotate(instanceList=('KC',), axisPoint=(0, 0, 0), axisDirection=(0, 1, 0), angle=90.0)
    a.translate(instanceList=('KC',), vector=(-LC - 1.0, 0, 0))
    ikn = a.Instance(name='KN', part=kn, dependent=ON)
    a.rotate(instanceList=('KN',), axisPoint=(0, 0, 0), axisDirection=(1, 0, 0), angle=-90.0)
    a.InstanceFromBooleanMerge(name='MERGED', instances=(ic, i_n), originalInstances=SUPPRESS, domain=GEOMETRY)
    a.InstanceFromBooleanCut(name='TEE', instanceToBeCut=a.instances['MERGED-1'], cuttingInstances=(ikc, ikn),
                             originalInstances=SUPPRESS)
    # half model: keep z >= 0
    bz = m.Part(name='BOX_Z', dimensionality=THREE_D, type=DEFORMABLE_BODY)
    skz = m.ConstrainedSketch(name='BOX_Z', sheetSize=2 * big)
    skz.rectangle(point1=(-big, -big), point2=(big, big))
    bz.BaseSolidExtrude(sketch=skz, depth=big)
    ib = a.Instance(name='BZ', part=bz, dependent=ON)
    a.translate(instanceList=('BZ',), vector=(0, 0, -big))
    a.InstanceFromBooleanCut(name='HALF', instanceToBeCut=a.instances['TEE-1'], cuttingInstances=(ib,),
                             originalInstances=SUPPRESS)
    p = m.parts['HALF']
    # partitions: x = 0 (the transverse gauge lines), and the edges of the fine zone
    for plane, off in ((YZPLANE, 0.0), (YZPLANE, RO + NEAR), (YZPLANE, -(RO + NEAR)), (XZPLANE, RO + NEAR)):
        dp = p.DatumPlaneByPrincipalPlane(principalPlane=plane, offset=off)
        try:
            p.PartitionCellByDatumPlane(datumPlane=p.datums[dp.id], cells=p.cells)
        except Exception as exc:
            log('    (partition at %.2f not made: %s)' % (off, exc))
    log('    half model: %d cells' % len(p.cells))
    # material, section
    m.Material(name='STEEL').Elastic(table=((E_MOD, NU),))
    m.HomogeneousSolidSection(name='SEC', material='STEEL')
    p.SectionAssignment(region=p.Set(name='ALL', cells=p.cells), sectionName='SEC')
    # mesh
    p.setMeshControls(regions=p.cells, elemShape=TET, technique=FREE)
    p.setElementType(regions=(p.cells,), elemTypes=(mesh.ElemType(elemCode=C3D10, elemLibrary=STANDARD),))
    p.seedPart(size=H_FAR, deviationFactor=0.05, minSizeFactor=0.05)
    tol = 1e-3
    fine, near = [], []
    for e in p.edges:
        x, y, z = e.pointOn[0]
        rc, rn = math.hypot(y, z), math.hypot(x, z)
        on_c = (pyabs(rc - RO) < tol or pyabs(rc - RI) < tol)
        on_n = (pyabs(rn - RO) < tol or pyabs(rn - RI) < tol)
        if on_c and on_n:
            fine.append(e)                                        # junction (intersection) curves
        elif (pyabs(z) < tol or pyabs(x) < tol) and pyabs(x) < RO + NEAR + tol and y < RO + NEAR + tol:
            fine.append(e)                                        # gauge lines in the fine zone
        elif (pyabs(z) < tol or pyabs(x) < tol) and (pyabs(x) < 12.0 and y < 12.0):
            near.append(e)                                        # gauge lines further out (to 10.95 in.)
    p.seedEdgeBySize(edges=tuple(fine), size=H_FINE, deviationFactor=0.05, constraint=FINER)
    if near:
        p.seedEdgeBySize(edges=tuple(near), size=H_NEAR, deviationFactor=0.05, constraint=FINER)
    p.generateMesh()
    n_el = len(p.elements)
    log('    mesh: %d C3D10 elements, %d nodes (junction / gauge lines %.3f in., further %.3f in., far %.2f in.; '
        '%d fine + %d near seeded edges)' % (n_el, len(p.nodes), H_FINE, H_NEAR, H_FAR, len(fine), len(near)))
    if n_el == 0:
        raise RuntimeError('mesh failed')
    a.regenerate()
    inst = a.instances['HALF-1']
    # faces
    fx0 = [f for f in inst.faces if pyabs(f.pointOn[0][0] + LC) < tol]              # built-in end
    fx1 = [f for f in inst.faces if pyabs(f.pointOn[0][0] - LC) < tol]              # free cylinder end
    fy1 = [f for f in inst.faces if pyabs(f.pointOn[0][1] - LN) < tol]              # nozzle end
    fsym = [f for f in inst.faces if pyabs(f.pointOn[0][2]) < tol]
    fin = []
    for f in inst.faces:
        x, y, z = f.pointOn[0]
        if pyabs(math.hypot(y, z) - RI) < tol or pyabs(math.hypot(x, z) - RI) < tol:
            fin.append(f)
    fa = lambda L: inst.faces.findAt(*[(f.pointOn[0],) for f in L])
    a.Set(name='FIXED', faces=fa(fx0))
    a.Surface(name='END_C', side1Faces=fa(fx1))
    a.Surface(name='END_N', side1Faces=fa(fy1))
    a.Set(name='SYM', faces=fa(fsym))
    a.Surface(name='INSIDE', side1Faces=fa(fin))
    log('    faces: built-in %d, free end %d, nozzle end %d, symmetry %d, inside %d'
        % (len(fx0), len(fx1), len(fy1), len(fsym), len(fin)))
    rc = a.ReferencePoint(point=(LC, 0.0, 0.0)); a.Set(name='RP_C', referencePoints=(a.referencePoints[rc.id],))
    rn = a.ReferencePoint(point=(0.0, LN, 0.0)); a.Set(name='RP_N', referencePoints=(a.referencePoints[rn.id],))
    m.Coupling(name='PLATE_C', controlPoint=a.sets['RP_C'], surface=a.surfaces['END_C'], influenceRadius=WHOLE_SURFACE,
               couplingType=KINEMATIC, u1=ON, u2=ON, u3=ON, ur1=ON, ur2=ON, ur3=ON)
    m.Coupling(name='PLATE_N', controlPoint=a.sets['RP_N'], surface=a.surfaces['END_N'], influenceRadius=WHOLE_SURFACE,
               couplingType=KINEMATIC, u1=ON, u2=ON, u3=ON, ur1=ON, ur2=ON, ur3=ON)
    m.StaticStep(name='PRESSURE', previous='Initial')
    m.EncastreBC(name='BUILT_IN', createStepName='Initial', region=a.sets['FIXED'])
    m.ZsymmBC(name='SYMMETRY', createStepName='Initial', region=a.sets['SYM'])
    for rp in ('RP_C', 'RP_N'):          # the end plates lie on the symmetry plane: keep them symmetric
        m.DisplacementBC(name='SYM_' + rp, createStepName='Initial', region=a.sets[rp], u3=0.0, ur1=0.0, ur2=0.0)
    m.Pressure(name='P', createStepName='PRESSURE', region=a.surfaces['INSIDE'], magnitude=P)
    thrust = P * math.pi * RI ** 2 / 2.0     # half model
    m.ConcentratedForce(name='THRUST_C', createStepName='PRESSURE', region=a.sets['RP_C'], cf1=thrust)
    m.ConcentratedForce(name='THRUST_N', createStepName='PRESSURE', region=a.sets['RP_N'], cf2=thrust)
    m.fieldOutputRequests['F-Output-1'].setValues(variables=('S', 'U', 'RF'))
    log('    loads: p = %g psi inside, end thrust %.1f lbf on each free end (half model); nominal stress %.0f psi'
        % (P, thrust, SNOM))
    return m, n_el


# ---------------------------------------------------------------- read-out
def junction_points(n=7200):
    """Mid-surface intersection curve (z >= 0 and its mirror), parametrised by the angle phi around the nozzle axis:
    nozzle mid-surface (x, z) = RM (cos phi, sin phi); cylinder mid-surface y = sqrt(RM^2 - z^2)."""
    pts = []
    for k in range(n + 1):
        ph = 2.0 * math.pi * k / n
        x, z = RM * math.cos(ph), RM * math.sin(ph)
        pts.append((math.degrees(ph), x, math.sqrt(pymax(RM * RM - z * z, 0.0)), z))
    return pts


def read_nodes(job):
    odb = session.openOdb(name=job + '.odb', readOnly=True)
    try:
        inst = odb.rootAssembly.instances['HALF-1']
        xyz = dict((n.label, n.coordinates) for n in inst.nodes)
        S = odb.steps['PRESSURE'].frames[-1].fieldOutputs['S'].getSubset(position=ELEMENT_NODAL)
        acc = {}
        for v in S.values:
            a_ = acc.setdefault(v.nodeLabel, [0.0] * 7)
            for i in range(6):
                a_[i] += v.data[i]
            a_[6] += 1
        st = dict((k, [s / a_[6] for s in a_[:6]]) for k, a_ in acc.items())
    finally:
        odb.close()
    return xyz, st


def tensor(s):
    s11, s22, s33, s12, s13, s23 = s
    return [[s11, s12, s13], [s12, s22, s23], [s13, s23, s33]]


def comp(sig, u, v):
    return pysum(u[i] * sig[i][j] * v[j] for i in range(3) for j in range(3))


def inplane_principal(sig, t1, t2):
    a_, b_, c_ = comp(sig, t1, t1), comp(sig, t2, t2), comp(sig, t1, t2)
    r = math.sqrt(((a_ - b_) / 2.0) ** 2 + c_ * c_)
    return (a_ + b_) / 2.0 + r, (a_ + b_) / 2.0 - r


def norm(v):
    l = math.sqrt(pysum(c * c for c in v))
    return [c / l for c in v]


def cross(a_, b_):
    return [a_[1] * b_[2] - a_[2] * b_[1], a_[2] * b_[0] - a_[0] * b_[2], a_[0] * b_[1] - a_[1] * b_[0]]


def gauge_point(surface, line, member, s, jpts):
    """Point (x, y, z), unit vector LONG (along the gauge line, away from the junction) and the surface normal."""
    r = RO if surface == 'O' else RI
    if line == '0':                       # longitudinal plane z = 0, towards the free end / up the nozzle
        if member == 'C':
            return (RM + s, r, 0.0), [1.0, 0.0, 0.0], [0.0, 1.0, 0.0]
        return (r, RM + s, 0.0), [0.0, 1.0, 0.0], [1.0, 0.0, 0.0]
    if line == '180':                     # longitudinal plane, towards the built-in end
        if member == 'C':
            return (-(RM + s), r, 0.0), [-1.0, 0.0, 0.0], [0.0, 1.0, 0.0]
        return (-r, RM + s, 0.0), [0.0, 1.0, 0.0], [-1.0, 0.0, 0.0]
    if line == '270':                     # transverse plane x = 0 (mirrored to +z): start at the saddle (0, 0, RM)
        if member == 'C':                 # around the cylinder, downwards
            th = s / RM
            return (0.0, -r * math.sin(th), r * math.cos(th)), [0.0, -math.cos(th), -math.sin(th)], \
                   [0.0, -math.sin(th), math.cos(th)]
        return (0.0, s, r), [0.0, 1.0, 0.0], [0.0, 0.0, 1.0]
    # crotch rosettes: at angle phi, distance s from the mid-surface intersection, along the member surface
    ph = float(line.replace('crotch', ''))
    phm = ph if ph <= 180.0 else 360.0 - ph          # mirror the -z side onto the model (z >= 0)
    q = math.radians(phm)
    xj, zj = RM * math.cos(q), RM * math.sin(q)
    yj = math.sqrt(pymax(RM * RM - zj * zj, 0.0))
    if member == 'N':                     # up the nozzle wall
        return (r * math.cos(q), yj + s, r * math.sin(q)), [0.0, 1.0, 0.0], [math.cos(q), 0.0, math.sin(q)]
    # on the cylinder: move away from the nozzle, perpendicular to the junction curve, within the cylinder surface
    nc = [0.0, yj / RM, zj / RM]                                   # cylinder normal at the junction point
    q2 = q + 1e-4
    t_c = [RM * math.cos(q2) - xj, math.sqrt(pymax(RM * RM - (RM * math.sin(q2)) ** 2, 0.0)) - yj,
           RM * math.sin(q2) - zj]                                 # tangent of the junction curve
    d = norm(cross(nc, norm(t_c)))
    if pysum(d[i] * [xj, 0.0, zj][i] for i in range(3)) < 0:       # must point away from the nozzle axis
        d = [-c for c in d]
    if pyabs(phm - 90.0) < 1.0:                                     # saddle: the curve has a corner (d/D = 1);
        d = [0.0, -1.0, 0.0]                                        # the gauge line runs down around the cylinder
    pmid = [xj + s * d[0], yj + s * d[1], zj + s * d[2]]
    rr = math.hypot(pmid[1], pmid[2])                              # back onto the cylinder surface r
    pt = (pmid[0], pmid[1] * r / rr, pmid[2] * r / rr)
    return pt, d, [0.0, pt[1] / r, pt[2] / r]


GRID = {}


def build_grid(xyz):
    for k, c in xyz.items():
        GRID.setdefault((int(math.floor(c[0] / 0.1)), int(math.floor(c[1] / 0.1)), int(math.floor(c[2] / 0.1))),
                        []).append(k)


def near_nodes(pt):
    i0, j0, k0 = int(math.floor(pt[0] / 0.1)), int(math.floor(pt[1] / 0.1)), int(math.floor(pt[2] / 0.1))
    out = []
    for i in (i0 - 1, i0, i0 + 1):
        for j in (j0 - 1, j0, j0 + 1):
            for k in (k0 - 1, k0, k0 + 1):
                out.extend(GRID.get((i, j, k), []))
    return out


def value_at(pt, normal, xyz, st, member, surface):
    """Inverse-distance average of the nodal stress tensors of the 6 nearest SURFACE nodes of the right member."""
    r = RO if surface == 'O' else RI
    cand = []
    for k in near_nodes(pt):
        c = xyz[k]
        if k not in st:
            continue
        if member == 'C' and pyabs(math.hypot(c[1], c[2]) - r) > 2e-3:
            continue
        if member == 'N' and pyabs(math.hypot(c[0], c[2]) - r) > 2e-3:
            continue
        d2 = (c[0] - pt[0]) ** 2 + (c[1] - pt[1]) ** 2 + (c[2] - pt[2]) ** 2
        if d2 < 0.09 ** 2:
            cand.append((d2, k))
    cand.sort()
    cand = cand[:6]
    if not cand:
        return None, 0.0
    w = [1.0 / (math.sqrt(d2) + 1e-4) for d2, k in cand]
    sig = [[0.0] * 3 for _ in range(3)]
    for wi, (d2, k) in zip(w, cand):
        t = tensor(st[k])
        for i in range(3):
            for j in range(3):
                sig[i][j] += wi * t[i][j] / pysum(w)
    return sig, math.sqrt(cand[0][0])


def compare(job):
    xyz, st = read_nodes(job)
    build_grid(xyz)
    rows = []
    for r in csv.reader(l for l in open(MEAS) if not l.startswith('#')):
        if r[0] == 'surface':
            continue
        surf, line, member, pos = r[0], r[1], r[2], r[3]
        T_, L_, S_ = float(r[7]), float(r[8]), float(r[9])
        m1, m2 = (T_ + L_) / 2.0 + math.hypot((T_ - L_) / 2.0, S_), (T_ + L_) / 2.0 - math.hypot((T_ - L_) / 2.0, S_)
        s = POS[pos]
        pt, ulong, nrm = gauge_point(surf, line, member, s, None)
        if pt[2] < 0.0:                   # past the bottom of the cylinder (270 deg line, 8 in.): use the mirror image
            pt, ulong, nrm = (pt[0], pt[1], -pt[2]), [ulong[0], ulong[1], -ulong[2]], [nrm[0], nrm[1], -nrm[2]]
        sig, dmin = value_at(pt, nrm, xyz, st, member, surf)
        if sig is None:
            rows.append((surf, line, member, pos, s, T_, L_, m1, m2, None, None, None, None, None))
            continue
        ulong = norm([ulong[i] - pysum(ulong[j] * nrm[j] for j in range(3)) * nrm[i] for i in range(3)])
        utr = norm(cross(nrm, ulong))
        fL, fT = comp(sig, ulong, ulong), comp(sig, utr, utr)
        p1, p2 = inplane_principal(sig, ulong, utr)
        rows.append((surf, line, member, pos, s, T_, L_, m1, m2, fT, fL, p1, p2, dmin))
    with open('ornl2_compare.csv', 'w') as f:
        f.write('surface,line,member,pos,s_in,meas_TRANS,meas_LONG,meas_P1,meas_P2,FE_TRANS,FE_LONG,FE_P1,FE_P2,'
                'node_dist_in\n')
        for row in rows:
            f.write(','.join('' if v is None else (('%.4f' % v) if isinstance(v, float) else str(v)) for v in row) + '\n')
    # summary: largest measured and FE maximum principal stress, and the agreement on each line
    good = [rw for rw in rows if rw[11] is not None]
    mmax = pymax(good, key=lambda rw: rw[7])
    fmax = pymax(good, key=lambda rw: rw[11])
    log('    largest measured max. principal: %.0f psi (ratio %.2f) at %s-%s-%s-%s; FE there %.0f psi (ratio %.2f)'
        % (mmax[7], mmax[7] / SNOM, mmax[0], mmax[1], mmax[2], mmax[3], mmax[11], mmax[11] / SNOM))
    log('    largest FE max. principal at a gauge: %.0f psi (ratio %.2f) at %s-%s-%s-%s; measured there %.0f psi'
        % (fmax[11], fmax[11] / SNOM, fmax[0], fmax[1], fmax[2], fmax[3], fmax[7]))
    for key in ('0C', '0N', '270C', '270N', 'crotchC', 'crotchN'):
        sel = [rw for rw in good if (rw[1].startswith('crotch') and 'crotch' + rw[2] == key) or (rw[1] + rw[2] == key)]
        if not sel:
            continue
        err = [pyabs(rw[11] - rw[7]) / SNOM for rw in sel] + [pyabs(rw[12] - rw[8]) / SNOM for rw in sel]
        log('    %-8s %3d rosettes: mean |FE - test| = %.2f x nominal (%.0f psi), largest %.2f x nominal'
            % (key, len(sel), pysum(err) / len(err), pysum(err) / len(err) * SNOM, pymax(err)))
    return rows


def picture(obj, fname, odb=False):
    try:
        vp = session.viewports[session.currentViewportName]
        vp.setValues(displayedObject=obj)
        if odb:
            vp.odbDisplay.display.setValues(plotState=(CONTOURS_ON_DEF,))
            vp.odbDisplay.setPrimaryVariable(variableLabel='S', outputPosition=INTEGRATION_POINT,
                                             refinement=(INVARIANT, 'Max. Principal'))
            vp.odbDisplay.commonOptions.setValues(deformationScaling=UNIFORM, uniformScaleFactor=1.0)
        else:
            vp.partDisplay.setValues(mesh=ON)
        vp.viewportAnnotationOptions.setValues(triad=OFF, title=OFF, state=OFF, compass=OFF, legend=ON)
        session.printOptions.setValues(vpDecorations=OFF, vpBackground=OFF, reduceColors=False)
        session.pngOptions.setValues(imageSize=(1600, 1200))
        vp.view.setViewpoint(viewVector=(1.0, 0.7, 1.0), cameraUpVector=(0.0, 1.0, 0.0))
        vp.view.fitView()
        vp.view.zoom(zoomFactor=2.2)
        session.printToFile(fileName=fname, format=PNG, canvasObjects=(vp,))
    except Exception as exc:
        log('    (picture failed: %s)' % exc)


def main():
    if not os.path.exists(WORK):
        os.makedirs(WORK)
    os.chdir(WORK)
    log('=' * 100)
    log('Case 11 ORNL Model 2 (internal pressure), stage %s, refine %g, started %s'
        % (STAGE, REFINE, time.strftime('%Y-%m-%d %H:%M')))
    t0 = time.time()
    m, n_el = build()
    mdb.saveAs(pathName=JOB + '_model.cae')
    picture(m.parts['HALF'], JOB + '_mesh.png')
    if STAGE == 'GEOM':
        log('    GEOM stage: built and meshed (%.0f s). Not run.' % (time.time() - t0))
        return
    if not (os.path.exists(JOB + '.odb') and os.path.exists(JOB + '.sta')
            and 'COMPLETED SUCCESSFULLY' in open(JOB + '.sta').read()):
        j = mdb.Job(name=JOB, model=JOB, numCpus=NCPU, numDomains=NCPU, memory=80, memoryUnits=PERCENTAGE)
        j.submit(consistencyChecking=OFF)
        j.waitForCompletion()
    if not (os.path.exists(JOB + '.sta') and 'COMPLETED SUCCESSFULLY' in open(JOB + '.sta').read()):
        log('    JOB FAILED (see %s.dat / %s.msg)' % (JOB, JOB))
        return
    # checks: far-field hoop stress, reactions
    compare(JOB)
    try:
        odb = session.openOdb(name=JOB + '.odb', readOnly=True)
        picture(odb, JOB + '_maxprincipal.png', odb=True)
    except Exception as exc:
        log('    (result picture failed: %s)' % exc)
    log('    done in %.0f s. Results: ornl2_compare.csv' % (time.time() - t0))


main()
