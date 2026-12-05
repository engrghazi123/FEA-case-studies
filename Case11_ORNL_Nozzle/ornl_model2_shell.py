# -*- coding: utf-8 -*-
"""
Case 11 (L11) - Nozzle on a cylinder under internal pressure: Abaqus SHELL model against the measured strains of
ORNL thin-shell cylinder-to-cylinder MODEL 2 (Gwaltney, Bolt, Bryson, ORNL-5021, October 1975, US government report).

Why shells (and not the solid model ornl_model2.py): the wall is thin (t = 0.1 in., D/t = 100). The free tetrahedral
mesh of the solid model needed 7.2 million C3D10 elements at the normal mesh level (server test, 2 Dec 2026), which
cannot be solved on 2 cores. The report itself compares the gauges with thin-shell theory, so a shell model on the
MID-SURFACES is the natural first model. Read-out on the outer and inner surface = the two shell faces (SPOS / SNEG).

TEST MODEL (ORNL-5021, Fig. 1, Fig. 2, Table 1; inches): cylinder and nozzle OD 10.0, wall 0.10 (d/D = 1), no fillets,
  no reinforcement; cylinder length 39 (19.5 each side of the nozzle axis), nozzle length 19.5 from the cylinder axis;
  one cylinder end built in; the free cylinder end and the nozzle end have heavy fixtures (rigid end plates here,
  kinematic coupling), closed ends -> end thrust p pi r_i^2; E = 30e6 psi, nu = 0.3; p = 60 psi;
  nominal stress p R_m / t = 2970 psi.
MODEL: mid-surfaces (radius R_m = 4.95 in.), half model (z >= 0), S4R shells (a few S3R where the mesher needs them),
  5 section points through the wall. Axes: cylinder along x (built-in end at x = -19.5), nozzle along y;
  0 deg = crown towards the FREE end (+x), 90 deg = saddle (+z; the report's 270 deg line is its mirror image).
READ-OUT: rosette positions are measured from the line where the two MID-surfaces intersect (as in the report). At each
  rosette: inverse-distance average of the 4 nearest element centroids of the right member, on the right face (outer or
  inner, found from each element's normal); stresses along / across the gauge line and the in-plane principal stresses.
STAGES: ORNL_STAGE=GEOM (build + mesh + picture), RUN (default) or POST (read-out again from the finished odb).  ORNL_REFINE (default 1; 1.5 = elements 1.5 x smaller).
Results: results_ornl2_shell/ (or results_ornl2_shell_fine1p5/): ornl2_compare.csv, run_log.txt, pictures.
MESH v2 (2 Dec 2026): v1 seeded the whole gauge lines inside the 7.5 in. zone at 0.025 in. -> 979 000 elements. Now only
  a junction band of 1.2 in. gets 0.025 in.; the rest of the zone 0.06 in.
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
H_FINE = 0.025 / REFINE              # junction curve and gauge lines in the junction band (t / 4)
H_NEAR = 0.06 / REFINE               # rest of the fine zone, gauge lines further out
H_FAR = 0.30 / REFINE                # far from the junction
NEAR = 2.5                            # fine zone: |x| < RO + NEAR on the cylinder, y < RO + NEAR on the nozzle
BAND = 1.2                            # junction band (finest mesh): |x| < RM + BAND, -BAND < y < RM + BAND
                                      # (covers the rosettes up to position F = 1 in. from the junction)
TAGR = ('%g' % REFINE).replace('.', 'p')
WORK = 'results_ornl2_shell' + ('' if REFINE == 1.0 else '_fine' + TAGR)
JOB = 'ORNL2_SH' + ('' if REFINE == 1.0 else '_fine' + TAGR)      # no '.' allowed in Abaqus names
POS = {'*': 0.0, 'A': 0.125, 'B': 0.25, 'C': 0.375, 'D': 0.5, 'E': 0.625, 'F': 1.0, 'G': 1.5, 'H': 2.0, 'J': 3.0,
       'K': 4.0, 'L': 6.0, 'M': 8.0, 'N': 10.95}
HERE = os.getcwd()
MEAS = os.path.join(HERE, 'ornl_model2_measured.csv')
TOL = 1e-3


def log(msg):
    print(msg)
    with open('run_log.txt', 'a') as f:
        f.write(msg + '\n')


def shell_tube(m, name, r, length):
    sk = m.ConstrainedSketch(name=name, sheetSize=100.0)
    sk.CircleByCenterPerimeter(center=(0.0, 0.0), point1=(r, 0.0))
    p = m.Part(name=name, dimensionality=THREE_D, type=DEFORMABLE_BODY)
    p.BaseShellExtrude(sketch=sk, depth=length)
    return p


def on_cyl(c):
    return pyabs(math.hypot(c[1], c[2]) - RM) < TOL


def on_noz(c):
    return pyabs(math.hypot(c[0], c[2]) - RM) < TOL


def build():
    if JOB in mdb.models.keys():
        del mdb.models[JOB]
    m = mdb.Model(name=JOB)
    a = m.rootAssembly
    a.DatumCsysByDefault(CARTESIAN)
    pc, pn = shell_tube(m, 'CYL', RM, 2 * LC), shell_tube(m, 'NOZ', RM, LN)
    ic = a.Instance(name='C', part=pc, dependent=ON)
    a.rotate(instanceList=('C',), axisPoint=(0, 0, 0), axisDirection=(0, 1, 0), angle=90.0)      # +z -> +x
    a.translate(instanceList=('C',), vector=(-LC, 0, 0))
    i_n = a.Instance(name='N', part=pn, dependent=ON)
    a.rotate(instanceList=('N',), axisPoint=(0, 0, 0), axisDirection=(1, 0, 0), angle=-90.0)     # +z -> +y
    a.InstanceFromBooleanMerge(name='TEE0', instances=(ic, i_n), keepIntersections=ON,
                               originalInstances=SUPPRESS, domain=GEOMETRY)
    p = m.parts['TEE0']
    # remove the nozzle inside the cylinder and the cylinder patch inside the nozzle (the hole)
    rem = []
    for f in p.faces:
        x, y, z = f.pointOn[0]
        if on_noz((x, y, z)) and math.hypot(y, z) < RM - TOL:
            rem.append(f)
        elif on_cyl((x, y, z)) and y > 0.0 and math.hypot(x, z) < RM - TOL:
            rem.append(f)
    log('    merged shell: %d faces, removing %d inside faces' % (len(p.faces), len(rem)))
    if not rem:
        raise RuntimeError('the merge did not split the faces at the intersection')
    p.RemoveFaces(faceList=tuple(rem), deleteCells=False)
    # half model: cut at z = 0 and remove z < 0
    dz = p.DatumPlaneByPrincipalPlane(principalPlane=XYPLANE, offset=0.0)
    p.PartitionFaceByDatumPlane(datumPlane=p.datums[dz.id], faces=p.faces)
    neg = [f for f in p.faces if f.pointOn[0][2] < -TOL]
    p.RemoveFaces(faceList=tuple(neg), deleteCells=False)
    # partitions: x = 0 (transverse gauge lines), edges of the fine zone
    for plane, off in ((YZPLANE, 0.0), (YZPLANE, RO + NEAR), (YZPLANE, -(RO + NEAR)), (XZPLANE, RO + NEAR),
                       (YZPLANE, RM + BAND), (YZPLANE, -(RM + BAND)), (XZPLANE, RM + BAND), (XZPLANE, -BAND)):
        dp = p.DatumPlaneByPrincipalPlane(principalPlane=plane, offset=off)
        try:
            p.PartitionFaceByDatumPlane(datumPlane=p.datums[dp.id], faces=p.faces)
        except Exception as exc:
            log('    (partition at %.2f not made: %s)' % (off, exc))
    log('    half model: %d faces, %d edges' % (len(p.faces), len(p.edges)))
    # material, section (5 points through the wall)
    m.Material(name='STEEL').Elastic(table=((E_MOD, NU),))
    m.HomogeneousShellSection(name='SEC', material='STEEL', thickness=T, numIntPts=5, idealization=NO_IDEALIZATION)
    p.SectionAssignment(region=p.Set(name='ALL', faces=p.faces), sectionName='SEC')
    # mesh
    p.setMeshControls(regions=p.faces, elemShape=QUAD_DOMINATED, technique=FREE)
    p.setElementType(regions=(p.faces,), elemTypes=(mesh.ElemType(elemCode=S4R, elemLibrary=STANDARD),
                                                     mesh.ElemType(elemCode=S3R, elemLibrary=STANDARD)))
    p.seedPart(size=H_FAR, deviationFactor=0.05, minSizeFactor=0.05)
    fine, near = [], []
    for e in p.edges:
        x, y, z = e.pointOn[0]
        c_, n_ = on_cyl((x, y, z)), on_noz((x, y, z))
        in_zone = pyabs(x) < RO + NEAR + TOL and y < RO + NEAR + TOL
        in_band = pyabs(x) < RM + BAND + TOL and -BAND - TOL < y < RM + BAND + TOL
        on_line = pyabs(z) < TOL or pyabs(x) < TOL
        if c_ and n_:
            fine.append(e)                                        # junction curve
        elif on_line and in_band:
            fine.append(e)                                        # gauge lines in the junction band
        elif in_zone or (on_line and pyabs(x) < 12.0 and y < 12.0):
            near.append(e)                                        # rest of the fine zone, borders, lines further out
    p.seedEdgeBySize(edges=tuple(fine), size=H_FINE, deviationFactor=0.05, constraint=FINER)
    if near:
        p.seedEdgeBySize(edges=tuple(near), size=H_NEAR, deviationFactor=0.05, constraint=FINER)
    p.generateMesh()
    n_el = len(p.elements)
    n_tri = len([el for el in p.elements if len(el.connectivity) == 3])
    log('    mesh: %d shell elements (%d triangles), %d nodes (junction / gauge lines %.3f in., fine zone %.3f in., '
        'far %.2f in.; %d fine + %d near seeded edges)' % (n_el, n_tri, len(p.nodes), H_FINE, H_NEAR, H_FAR,
                                                            len(fine), len(near)))
    if n_el == 0:
        raise RuntimeError('mesh failed')
    a.regenerate()
    inst = a.instances['TEE0-1']
    # edges and faces for the boundary conditions and the pressure
    ex0 = [e for e in inst.edges if pyabs(e.pointOn[0][0] + LC) < TOL]            # built-in end
    ex1 = [e for e in inst.edges if pyabs(e.pointOn[0][0] - LC) < TOL]            # free cylinder end
    ey1 = [e for e in inst.edges if pyabs(e.pointOn[0][1] - LN) < TOL]            # nozzle end
    esym = [e for e in inst.edges if pyabs(e.pointOn[0][2]) < TOL and pyabs(e.pointOn[0][0] + LC) > TOL
            and pyabs(e.pointOn[0][0] - LC) > TOL and pyabs(e.pointOn[0][1] - LN) > TOL]
    ea = lambda L: inst.edges.findAt(*[(e.pointOn[0],) for e in L])
    fa = lambda L: inst.faces.findAt(*[(f.pointOn[0],) for f in L])
    # pressure acts on the INSIDE: positive pressure pushes against the face normal, so a face whose normal points
    # towards the tube axis gets the pressure on side 1, a face whose normal points outwards gets it on side 2
    s1, s2 = [], []
    for f in inst.faces:
        x, y, z = f.pointOn[0]
        nrm = f.getNormal(point=(x, y, z)) if hasattr(f, 'getNormal') else None
        if nrm is None:
            raise RuntimeError('face.getNormal not available in this Abaqus version')
        rad = [0.0, y, z] if on_cyl((x, y, z)) else [x, 0.0, z]
        (s2 if pysum(nrm[i] * rad[i] for i in range(3)) > 0.0 else s1).append(f)
    kw = {}
    if s1:
        kw['side1Faces'] = fa(s1)
    if s2:
        kw['side2Faces'] = fa(s2)
    a.Surface(name='INSIDE', **kw)
    a.Set(name='FIXED', edges=ea(ex0))
    a.Surface(name='END_C', side1Edges=ea(ex1))
    a.Surface(name='END_N', side1Edges=ea(ey1))
    a.Set(name='SYM', edges=ea(esym))
    log('    edges: built-in %d, free end %d, nozzle end %d, symmetry %d;  faces: normal inwards %d, outwards %d'
        % (len(ex0), len(ex1), len(ey1), len(esym), len(s1), len(s2)))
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
    thrust = P * math.pi * RI ** 2 / 2.0     # closed end, inside area, half model
    m.ConcentratedForce(name='THRUST_C', createStepName='PRESSURE', region=a.sets['RP_C'], cf1=thrust)
    m.ConcentratedForce(name='THRUST_N', createStepName='PRESSURE', region=a.sets['RP_N'], cf2=thrust)
    m.fieldOutputRequests['F-Output-1'].setValues(variables=('S', 'U', 'RF', 'SF'))
    log('    loads: p = %g psi inside, end thrust %.1f lbf on each free end (half model); nominal stress %.0f psi'
        % (P, thrust, SNOM))
    return m, n_el


# ---------------------------------------------------------------- read-out
def norm(v):
    l = math.sqrt(pysum(c * c for c in v))
    return [c / l for c in v]


def cross(a_, b_):
    return [a_[1] * b_[2] - a_[2] * b_[1], a_[2] * b_[0] - a_[0] * b_[2], a_[0] * b_[1] - a_[1] * b_[0]]


def dot(a_, b_):
    return pysum(a_[i] * b_[i] for i in range(3))


def comp(sig, u, v):
    return pysum(u[i] * sig[i][j] * v[j] for i in range(3) for j in range(3))


def inplane_principal(sig, t1, t2):
    a_, b_, c_ = comp(sig, t1, t1), comp(sig, t2, t2), comp(sig, t1, t2)
    r = math.sqrt(((a_ - b_) / 2.0) ** 2 + c_ * c_)
    return (a_ + b_) / 2.0 + r, (a_ + b_) / 2.0 - r


def default_axes(n):
    """Abaqus default local directions on a shell: 1 = projection of global X (global Z if X is within 0.1 deg of the
    normal), 2 = n x 1."""
    ref = [1.0, 0.0, 0.0] if pyabs(n[0]) < math.cos(math.radians(0.1)) else [0.0, 0.0, 1.0]
    e1 = norm([ref[i] - dot(ref, n) * n[i] for i in range(3)])
    return e1, cross(n, e1)


FALLBACK = [0]


def read_shell(job):
    """Per element: centroid, member (C / N), and the global stress tensor on the OUTER and INNER face."""
    odb = session.openOdb(name=job + '.odb', readOnly=True)
    try:
        inst = odb.rootAssembly.instances['TEE0-1']
        xyz = dict((n.label, n.coordinates) for n in inst.nodes)
        info = {}
        for el in inst.elements:
            pts = [xyz[k] for k in el.connectivity]
            cen = [pysum(p_[i] for p_ in pts) / len(pts) for i in range(3)]
            if len(pts) == 4:
                n = norm(cross([pts[2][i] - pts[0][i] for i in range(3)], [pts[3][i] - pts[1][i] for i in range(3)]))
            else:
                n = norm(cross([pts[1][i] - pts[0][i] for i in range(3)], [pts[2][i] - pts[0][i] for i in range(3)]))
            dc, dn = pyabs(math.hypot(cen[1], cen[2]) - RM), pyabs(math.hypot(cen[0], cen[2]) - RM)
            mem = 'C' if dc <= dn else 'N'
            rad = norm([0.0, cen[1], cen[2]]) if mem == 'C' else norm([cen[0], 0.0, cen[2]])
            info[el.label] = {'c': cen, 'n': n, 'm': mem, 'pos_is_outer': dot(n, rad) > 0.0}
        fo = odb.steps['PRESSURE'].frames[-1].fieldOutputs['S']
        lab = list(fo.componentLabels)
        sp_all = {}
        for v in fo.values:
            sp_all.setdefault(v.elementLabel, []).append(v)
        for k, vals in sp_all.items():
            if k not in info:
                continue
            nums = [v.sectionPoint.number for v in vals]
            lo, hi = pymin(nums), pymax(nums)
            for v in vals:
                if v.sectionPoint.number not in (lo, hi):
                    continue
                s = dict(zip(lab, v.data))
                try:
                    lcs = v.localCoordSystem
                    e1, e2 = list(lcs[0]), list(lcs[1])
                except Exception:
                    FALLBACK[0] += 1
                    e1, e2 = default_axes(info[k]['n'])
                s11, s22, s12 = s.get('S11', 0.0), s.get('S22', 0.0), s.get('S12', 0.0)
                sig = [[s11 * e1[i] * e1[j] + s22 * e2[i] * e2[j] + s12 * (e1[i] * e2[j] + e2[i] * e1[j])
                        for j in range(3)] for i in range(3)]
                top = (v.sectionPoint.number == hi)
                outer = top if info[k]['pos_is_outer'] else (not top)
                info[k]['O' if outer else 'I'] = sig
                c_, r_ = (s11 + s22) / 2.0, math.sqrt(((s11 - s22) / 2.0) ** 2 + s12 * s12)
                info[k]['P1' + ('O' if outer else 'I')] = c_ + r_      # in-plane max. principal on that face
    finally:
        odb.close()
    if FALLBACK[0]:
        log('    (local axes from the default shell rule for %d values: localCoordSystem not in the odb)' % FALLBACK[0])
    return info


def gauge_point(line, member, s):
    """Point on the MID-surface, unit vector LONG (along the gauge line, away from the junction) and the normal."""
    r = RM
    if line == '0':
        if member == 'C':
            return (RM + s, r, 0.0), [1.0, 0.0, 0.0], [0.0, 1.0, 0.0]
        return (r, RM + s, 0.0), [0.0, 1.0, 0.0], [1.0, 0.0, 0.0]
    if line == '180':
        if member == 'C':
            return (-(RM + s), r, 0.0), [-1.0, 0.0, 0.0], [0.0, 1.0, 0.0]
        return (-r, RM + s, 0.0), [0.0, 1.0, 0.0], [-1.0, 0.0, 0.0]
    if line == '270':                     # transverse plane x = 0 (mirrored to +z): start at the saddle (0, 0, RM)
        if member == 'C':
            th = s / RM
            return (0.0, -r * math.sin(th), r * math.cos(th)), [0.0, -math.cos(th), -math.sin(th)], \
                   [0.0, -math.sin(th), math.cos(th)]
        return (0.0, s, r), [0.0, 1.0, 0.0], [0.0, 0.0, 1.0]
    ph = float(line.replace('crotch', ''))
    phm = ph if ph <= 180.0 else 360.0 - ph
    q = math.radians(phm)
    xj, zj = RM * math.cos(q), RM * math.sin(q)
    yj = math.sqrt(pymax(RM * RM - zj * zj, 0.0))
    if member == 'N':
        return (r * math.cos(q), yj + s, r * math.sin(q)), [0.0, 1.0, 0.0], [math.cos(q), 0.0, math.sin(q)]
    nc = [0.0, yj / RM, zj / RM]
    q2 = q + 1e-4
    t_c = [RM * math.cos(q2) - xj, math.sqrt(pymax(RM * RM - (RM * math.sin(q2)) ** 2, 0.0)) - yj,
           RM * math.sin(q2) - zj]
    d = norm(cross(nc, norm(t_c)))
    if pysum(d[i] * [xj, 0.0, zj][i] for i in range(3)) < 0:
        d = [-c for c in d]
    if pyabs(phm - 90.0) < 1.0:
        d = [0.0, -1.0, 0.0]
    pmid = [xj + s * d[0], yj + s * d[1], zj + s * d[2]]
    rr = math.hypot(pmid[1], pmid[2])
    pt = (pmid[0], pmid[1] * r / rr, pmid[2] * r / rr)
    return pt, d, [0.0, pt[1] / r, pt[2] / r]


GRID, GS = {}, 0.2


def build_grid(info):
    for k, d in info.items():
        c = d['c']
        GRID.setdefault((int(math.floor(c[0] / GS)), int(math.floor(c[1] / GS)), int(math.floor(c[2] / GS))),
                        []).append(k)


def value_at(pt, info, member, side):
    i0, j0, k0 = int(math.floor(pt[0] / GS)), int(math.floor(pt[1] / GS)), int(math.floor(pt[2] / GS))
    cand = []
    for i in range(i0 - 2, i0 + 3):
        for j in range(j0 - 2, j0 + 3):
            for k in range(k0 - 2, k0 + 3):
                for e in GRID.get((i, j, k), []):
                    d = info[e]
                    if d['m'] != member or side not in d:
                        continue
                    c = d['c']
                    d2 = (c[0] - pt[0]) ** 2 + (c[1] - pt[1]) ** 2 + (c[2] - pt[2]) ** 2
                    if d2 < 0.35 ** 2:
                        cand.append((d2, e))
    cand.sort()
    cand = cand[:4]
    if not cand:
        return None, 0.0
    w = [1.0 / (math.sqrt(d2) + 1e-4) for d2, e in cand]
    sig = [[0.0] * 3 for _ in range(3)]
    for wi, (d2, e) in zip(w, cand):
        t = info[e][side]
        for i in range(3):
            for j in range(3):
                sig[i][j] += wi * t[i][j] / pysum(w)
    return sig, math.sqrt(cand[0][0])


def far_check(info):
    """Equilibrium check: around the cut x = -12 in. the axial MEMBRANE force (mean of outer and inner face) must add up
    to the end thrust that reaches the free end (half model: p pi r_i^2 / 2). The axial stress itself is NOT uniform there:
    the cylinder is short (L = 3.9 D) and the hole is as wide as the cylinder, so the top line carries more than the
    bottom. (Version 1 compared one point with p r_i^2 / (2 R_m t) - wrong idea; the measured gauges at 6 in. from the
    junction show the same non-uniform axial stress.)"""
    n, tot, sx = 180, 0.0, []
    for k in range(n + 1):
        th = math.pi * k / n
        pt = (-12.0, RM * math.cos(th), RM * math.sin(th))
        so, d1 = value_at(pt, info, 'C', 'O')
        si, d2 = value_at(pt, info, 'C', 'I')
        if so is None or si is None:
            log('    (equilibrium check: no element near %s)' % (pt,))
            return
        sm = 0.5 * (comp(so, [1.0, 0, 0], [1.0, 0, 0]) + comp(si, [1.0, 0, 0], [1.0, 0, 0]))
        hoop = [0.0, -math.sin(th), math.cos(th)]
        hm = 0.5 * (comp(so, hoop, hoop) + comp(si, hoop, hoop))
        sx.append((th, sm, hm))
        tot += sm * T * RM * math.pi / n * (0.5 if k in (0, n) else 1.0)
    thrust = P * math.pi * RI ** 2 / 2.0
    log('    equilibrium check at x = -12 in.: axial membrane force %.0f lbf, end thrust %.0f lbf (%.1f %%)'
        % (tot, thrust, 100.0 * (tot / thrust - 1.0)))
    log('      axial membrane stress around the cut: top %.0f, side %.0f, bottom %.0f psi (mean p r_i^2/(2 R_m t) = %.0f);'
        ' hoop membrane: top %.0f, side %.0f, bottom %.0f psi (p R_m / t = %.0f)'
        % (sx[0][1], sx[n // 2][1], sx[-1][1], P * RI ** 2 / (2 * RM * T), sx[0][2], sx[n // 2][2], sx[-1][2], SNOM))


def compare(job):
    info = read_shell(job)
    build_grid(info)
    far_check(info)
    rows = []
    for r in csv.reader(l for l in open(MEAS) if not l.startswith('#')):
        if r[0] == 'surface':
            continue
        surf, line, member, pos = r[0], r[1], r[2], r[3]
        T_, L_, S_ = float(r[7]), float(r[8]), float(r[9])
        m1, m2 = (T_ + L_) / 2.0 + math.hypot((T_ - L_) / 2.0, S_), (T_ + L_) / 2.0 - math.hypot((T_ - L_) / 2.0, S_)
        s = POS[pos]
        pt, ulong, nrm = gauge_point(line, member, s)
        if pt[2] < 0.0:
            pt, ulong, nrm = (pt[0], pt[1], -pt[2]), [ulong[0], ulong[1], -ulong[2]], [nrm[0], nrm[1], -nrm[2]]
        sig, dmin = value_at(pt, info, member, surf)
        if sig is None:
            rows.append((surf, line, member, pos, s, T_, L_, m1, m2, None, None, None, None, None))
            continue
        ulong = norm([ulong[i] - dot(ulong, nrm) * nrm[i] for i in range(3)])
        utr = norm(cross(nrm, ulong))
        fL, fT = comp(sig, ulong, ulong), comp(sig, utr, utr)
        p1, p2 = inplane_principal(sig, ulong, utr)
        rows.append((surf, line, member, pos, s, T_, L_, m1, m2, fT, fL, p1, p2, dmin))
    with open('ornl2_compare.csv', 'w') as f:
        f.write('surface,line,member,pos,s_in,meas_TRANS,meas_LONG,meas_P1,meas_P2,FE_TRANS,FE_LONG,FE_P1,FE_P2,'
                'centroid_dist_in\n')
        for row in rows:
            f.write(','.join('' if v is None else (('%.4f' % v) if isinstance(v, float) else str(v)) for v in row) + '\n')
    good = [rw for rw in rows if rw[11] is not None]
    log('    rosettes read: %d of %d' % (len(good), len(rows)))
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
    dense_lines(info)
    peak_anywhere(info)
    return rows


def fe_at(line, member, surf, s, info):
    pt, ulong, nrm = gauge_point(line, member, s)
    if pt[2] < 0.0:
        pt, ulong, nrm = (pt[0], pt[1], -pt[2]), [ulong[0], ulong[1], -ulong[2]], [nrm[0], nrm[1], -nrm[2]]
    sig, dmin = value_at(pt, info, member, surf)
    if sig is None:
        return None
    ulong = norm([ulong[i] - dot(ulong, nrm) * nrm[i] for i in range(3)])
    utr = norm(cross(nrm, ulong))
    return comp(sig, utr, utr), comp(sig, ulong, ulong)


def dense_lines(info):
    """FE stresses at many points along the gauge lines and round the junction (for smooth lines in the charts):
    fe_lines.csv with line, member, surface, s (in.) or phi (deg), FE TRANS and LONG (psi)."""
    with open('fe_lines.csv', 'w') as f:
        f.write('line,member,surface,s_in_or_phi_deg,FE_TRANS,FE_LONG\n')
        for line, member, smax in (('0', 'C', 8.0), ('0', 'N', 8.0), ('270', 'C', 8.0), ('270', 'N', 12.0)):
            ss = [0.0625 * k for k in range(1, 33)] + [2.0 + 0.25 * k for k in range(1, int((smax - 2.0) / 0.25) + 1)]
            for surf in ('O', 'I'):
                for sv in ss:
                    v = fe_at(line, member, surf, sv, info)
                    if v is not None:
                        f.write('%s,%s,%s,%.4f,%.1f,%.1f\n' % (line, member, surf, sv, v[0], v[1]))
        for member in ('C', 'N'):
            for surf in ('O', 'I'):
                for k in range(0, 145):                       # phi = 0 ... 360 deg in 2.5 deg steps, at position A
                    ph = 2.5 * k
                    v = fe_at('crotch%g' % ph, member, surf, POS['A'], info)
                    if v is not None:
                        f.write('crotch,%s,%s,%.2f,%.1f,%.1f\n' % (member, surf, ph, v[0], v[1]))
    log('    dense FE lines written: fe_lines.csv')


def peak_anywhere(info):
    """Highest in-plane maximum principal stress of any element (outer and inner face), for comparison with the
    'theoretical maximum stress ratio' of the 1975 ORNL shell model (ORNL-5021, Table 2: 7.7, outside cylinder, 0 deg).
    Note: element centroid values (S4R, one integration point), so the junction line itself is not sampled."""
    for side in ('O', 'I'):
        best = None
        for k, d in info.items():
            v = d.get('P1' + side)
            if v is not None and (best is None or v > best[0]):
                best = (v, k)
        if best is None:
            continue
        c = info[best[1]]['c']
        ph = math.degrees(math.atan2(c[2], c[0]))
        log('    highest max. principal anywhere, %s face: %.0f psi (ratio %.2f), element %d on the %s at x=%.3f y=%.3f z=%.3f '
            '(about %.0f deg round the nozzle)' % ('outer' if side == 'O' else 'inner', best[0], best[0] / SNOM, best[1],
                                                  'cylinder' if info[best[1]]['m'] == 'C' else 'nozzle', c[0], c[1], c[2], ph))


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
    if STAGE == 'POST':                   # read-out only, from the finished odb (no new model, no new run)
        log('=' * 100)
        log('Case 11 SHELL model, stage POST (read-out only), refine %g, %s' % (REFINE, time.strftime('%Y-%m-%d %H:%M')))
        compare(JOB)
        return
    log('=' * 100)
    log('Case 11 ORNL Model 2 SHELL model (internal pressure), stage %s, refine %g, started %s'
        % (STAGE, REFINE, time.strftime('%Y-%m-%d %H:%M')))
    t0 = time.time()
    m, n_el = build()
    mdb.saveAs(pathName=JOB + '_model.cae')
    picture(m.parts['TEE0'], JOB + '_mesh.png')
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
    compare(JOB)
    try:
        odb = session.openOdb(name=JOB + '.odb', readOnly=True)
        picture(odb, JOB + '_maxprincipal.png', odb=True)
    except Exception as exc:
        log('    (result picture failed: %s)' % exc)
    log('    done in %.0f s. Results: ornl2_compare.csv' % (time.time() - t0))


main()
