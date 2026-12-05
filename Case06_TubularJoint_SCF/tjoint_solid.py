# -*- coding: utf-8 -*-
"""
Case 06, part L5 - Tubular T-joint as a SOLID model WITH THE WELD, hot-spot SCF against Efthymiou (DNV-RP-C203).
Why: the shell model (no weld) gave a brace-side SCF 2-3 times the Efthymiou value. DNV-RP-C203 says the weld should
be in the model (or the shell must be corrected); this solid model includes it.

MODEL (same joints and load as the shell study, so the two can be compared):
  - QUARTER MODEL (x >= 0, z >= 0, symmetry on x = 0 and z = 0; test 2 full model had 940 000 elements);
  - chord (main tube) along z, length L = ALPHA*D/2, both ends fixed; brace (side tube) along +y, 90 degrees;
  - solid tubes (outer diameters D and d, walls T and t), joined, brace hole cut through the chord wall;
  - WELD: a concave fillet (Abaqus/CAE 'Round') of radius R_WELD = t along the outer brace-chord intersection,
    so the weld leg is about t on both members at the crown;
  - quadratic tetrahedra C3D10, small near the weld toes (h_f), larger far away;
  - brace end pulled with a uniform axial stress SIG_NOM = 100 MPa (linear static: the laptop licence is enough).
HOT SPOT (DNV-RP-C203 Sec. 4.2, read-out points measured FROM THE WELD TOE, outer surface, max principal stress):
  a = 0.2 sqrt(r t) on all lines;  b = 0.65 sqrt(r t) (brace), 0.4 (r t R T)^(1/4) (chord crown), pi R / 36 (chord saddle)
  (r, R = mid-surface radii of brace and chord, as in the shell study); linear extrapolation to the toe.
  The weld toe on each line is found from the geometry: the first surface node that is on the plain tube
  (distance from the tube axis = outer radius), not on the weld.
STAGES: TJS_STAGE=GEOM builds and meshes only (quick test: element count + a mesh picture);
        TJS_STAGE=RUN (default) also runs the job and does the hot-spot read-out.
Joints: TJS_RUNS (comma list, default J2). Cores: TJS_CPUS. Mesh: TJS_REFINE (2 = elements half as big).
Results: results_tjoint_solid/ (tjs_summary.csv, tjs_paths.csv, run_log.txt, pictures). Units: mm, N, MPa.
RUN: run_tjoint_solid_TEST_laptop.bat (GEOM) then run_tjoint_solid_laptop.bat.
"""
from __future__ import print_function
import os, math, time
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
pysum, pymin, pymax = _bi.sum, _bi.min, _bi.max

D = 1000.0
ALPHA = 16.0
E_MOD, NU = 210000.0, 0.3
SIG_NOM = 100.0
TOE_TOL = 0.05
BRACE_LEN = 3.0
STAGE = os.environ.get('TJS_STAGE', 'RUN').strip().upper()
NUM_CPUS = int(os.environ.get('TJS_CPUS', '4'))
REFINE = float(os.environ.get('TJS_REFINE', '1.0'))
WELD_F = float(os.environ.get('TJS_WELD', '1.0'))      # weld fillet radius = WELD_F * t (weld-size check: 1.5)
WORK = 'results_tjoint_solid' + ('' if REFINE == 1.0 else '_fine%g' % REFINE) + ('' if WELD_F == 1.0 else '_weld%g' % WELD_F)
JOINTS = [('J2_b06_g12_t05', 0.6, 12.0, 0.5), ('J8_b08_g20_t07', 0.8, 20.0, 0.7),
          ('J1_b04_g12_t05', 0.4, 12.0, 0.5)]
_sel = [x.strip() for x in os.environ.get('TJS_RUNS', 'J2_b06_g12_t05').split(',') if x.strip()]
JOINTS = [j for j in JOINTS if j[0] in _sel]


def log(msg):
    print(msg)
    with open('run_log.txt', 'a') as f:
        f.write(msg + '\n')


def efthymiou(beta, gamma, tau, alpha, theta_deg=90.0):
    """DNV-RP-C203 Table B-1, T/Y joint, axial load, chord ends fixed, eqs (1)-(4); F1 = 1 for alpha >= 12."""
    s = math.sin(math.radians(theta_deg))
    cs = gamma * tau ** 1.1 * (1.11 - 3.0 * (beta - 0.52) ** 2) * s ** 1.6
    cc = gamma ** 0.2 * tau * (2.65 + 5.0 * (beta - 0.65) ** 2) + tau * beta * (0.25 * alpha - 3.0) * s
    bs = 1.3 + gamma * tau ** 0.52 * alpha ** 0.1 * (0.187 - 1.25 * beta ** 1.1 * (beta - 0.96)) * s ** (2.7 - 0.01 * alpha)
    bc = 3.0 + gamma ** 1.2 * (0.12 * math.exp(-4.0 * beta) + 0.011 * beta ** 2 - 0.045) + beta * tau * (0.1 * alpha - 1.2)
    return {'chord_saddle': cs, 'chord_crown': cc, 'brace_saddle': bs, 'brace_crown': bc}


def solid_tube(m, name, ro, ri, length):
    sk = m.ConstrainedSketch(name=name, sheetSize=4.0 * D)
    sk.CircleByCenterPerimeter(center=(0.0, 0.0), point1=(ro, 0.0))
    if ri > 0:
        sk.CircleByCenterPerimeter(center=(0.0, 0.0), point1=(ri, 0.0))
    p = m.Part(name=name, dimensionality=THREE_D, type=DEFORMABLE_BODY)
    p.BaseSolidExtrude(sketch=sk, depth=length)
    return p


def build(name, beta, gamma, tau):
    T = D / (2.0 * gamma); d = beta * D; t = tau * T
    R, r = D / 2.0, d / 2.0                     # outer radii
    Rm, rm = R - T / 2.0, r - t / 2.0            # mid-surface radii (read-out distances, as in the shell study)
    L = ALPHA * D / 2.0
    Hb = R + BRACE_LEN * d
    rw = WELD_F * t                              # weld fillet radius
    hf = pymax(pymin(t, T) / 3.0, 3.0) / REFINE  # element size at the weld toes
    hc = pymax(D / 16.0 / REFINE, 6.0 * hf)      # element size far away (test 1: D/25 gave 1.2 million elements)
    if name in mdb.models.keys():
        del mdb.models[name]
    m = mdb.Model(name=name)
    pc = solid_tube(m, 'CHORD', R, R - T, L)
    pb = solid_tube(m, 'BRACE', r, r - t, Hb)
    pcut1 = solid_tube(m, 'CUT_BRACE_BORE', r - t, 0.0, Hb + 10.0)
    pcut2 = solid_tube(m, 'CUT_CHORD_BORE', R - T, 0.0, L + 10.0)
    a = m.rootAssembly
    a.DatumCsysByDefault(CARTESIAN)
    ic = a.Instance(name='C', part=pc, dependent=ON); a.translate(instanceList=('C',), vector=(0.0, 0.0, -L / 2.0))
    ib = a.Instance(name='B', part=pb, dependent=ON)
    a.rotate(instanceList=('B',), axisPoint=(0.0, 0.0, 0.0), axisDirection=(1.0, 0.0, 0.0), angle=-90.0)  # +z -> +y
    k1 = a.Instance(name='K1', part=pcut1, dependent=ON)
    a.rotate(instanceList=('K1',), axisPoint=(0.0, 0.0, 0.0), axisDirection=(1.0, 0.0, 0.0), angle=-90.0)
    k2 = a.Instance(name='K2', part=pcut2, dependent=ON); a.translate(instanceList=('K2',), vector=(0.0, 0.0, -L / 2.0 - 5.0))
    a.InstanceFromBooleanMerge(name='MERGED', instances=(ic, ib), originalInstances=SUPPRESS, domain=GEOMETRY)
    a.InstanceFromBooleanCut(name='JOINT0', instanceToBeCut=a.instances['MERGED-1'], cuttingInstances=(k1, k2),
                             originalInstances=SUPPRESS)
    p = m.parts['JOINT0']
    # outer intersection edge(s): on the brace outer surface (x^2+z^2 = r^2) and the chord outer surface (x^2+y^2 = R^2)
    tol = 0.5
    inter = [e for e in p.edges if abs(math.hypot(e.pointOn[0][0], e.pointOn[0][2]) - r) < tol
             and abs(math.hypot(e.pointOn[0][0], e.pointOn[0][1]) - R) < tol]
    log('    %d outer intersection edge(s) found' % len(inter))
    if not inter:
        raise RuntimeError('outer brace-chord intersection edge not found')
    p.Round(radius=rw, edgeList=tuple(inter))
    log('    weld fillet (Round) radius %.2f mm added' % rw)
    # QUARTER MODEL: geometry, supports and load are symmetric about x = 0 and z = 0 -> keep x >= 0, z >= 0 only
    big = 4.0 * (L + Hb)
    bx = m.Part(name='BOX_X', dimensionality=THREE_D, type=DEFORMABLE_BODY)
    skx = m.ConstrainedSketch(name='BOX_X', sheetSize=2.0 * big)
    skx.rectangle(point1=(-big, -big), point2=(0.0, big)); bx.BaseSolidExtrude(sketch=skx, depth=2.0 * big)
    bz = m.Part(name='BOX_Z', dimensionality=THREE_D, type=DEFORMABLE_BODY)
    skz = m.ConstrainedSketch(name='BOX_Z', sheetSize=2.0 * big)
    skz.rectangle(point1=(-big, -big), point2=(big, big)); bz.BaseSolidExtrude(sketch=skz, depth=big)
    a.regenerate()
    ix = a.Instance(name='BX', part=bx, dependent=ON); a.translate(instanceList=('BX',), vector=(0.0, 0.0, -big))
    iz = a.Instance(name='BZ', part=bz, dependent=ON); a.translate(instanceList=('BZ',), vector=(0.0, 0.0, -big))
    a.InstanceFromBooleanCut(name='JOINT', instanceToBeCut=a.instances['JOINT0-1'], cuttingInstances=(ix, iz),
                             originalInstances=SUPPRESS)
    p = m.parts['JOINT']
    log('    quarter model (symmetry planes x = 0 and z = 0): %d cell(s)' % len(p.cells))
    # PARTITIONS around the joint, so that the read-out lines (edges on the symmetry planes) can be seeded finely
    # over a limited length only (run 2: brace lines had 34 mm elements beyond the weld)
    ysad = math.sqrt(R * R - r * r)
    y_top = R + rw + 100.0                      # brace: fine up to here (read-out b = 0.65 sqrt(r t) is about 50 mm)
    y_low = ysad - 150.0                        # chord saddle line: fine down to here
    z_far = r + 150.0                           # chord crown line: fine out to here
    for plane, off in ((XZPLANE, y_top), (XZPLANE, y_low), (XYPLANE, z_far)):
        dp = p.DatumPlaneByPrincipalPlane(principalPlane=plane, offset=off)
        try:
            p.PartitionCellByDatumPlane(datumPlane=p.datums[dp.id], cells=p.cells)
        except Exception as exc:
            log('    (partition at %.0f not made: %s)' % (off, exc))
    log('    partitioned around the joint: %d cells' % len(p.cells))
    # OUTER SURFACE node set (brace outside, chord outside, weld fillet). Needed because in the quarter model the
    # read-out lines lie ON the symmetry planes, where interior nodes are also exposed (run 1 picked them up).
    outer = []
    for f_ in p.faces:
        x, y, z = f_.pointOn[0]
        db, dc = math.hypot(x, z), math.hypot(x, y)
        if abs(x) < tol or abs(z) < tol:                       # symmetry faces
            continue
        if abs(z - L / 2.0) < tol or abs(y - Hb) < tol:         # chord end, brace end
            continue
        if abs(y - y_top) < tol or abs(y - y_low) < tol or abs(z - z_far) < tol:   # inner partition faces
            continue
        if abs(db - (r - t)) < tol or abs(dc - (R - T)) < tol:  # brace bore, chord bore
            continue
        outer.append(f_)
    p.Set(name='OUTER', faces=p.faces.findAt(*[(f_.pointOn[0],) for f_ in outer]))
    log('    outer surface: %d face(s) (brace outside, chord outside, weld)' % len(outer))
    # material, section
    m.Material(name='STEEL').Elastic(table=((E_MOD, NU),))
    m.HomogeneousSolidSection(name='SEC', material='STEEL')
    p.SectionAssignment(region=p.Set(name='ALL', cells=p.cells), sectionName='SEC')
    # mesh: tets, fine at the weld (edges near the intersection), coarse elsewhere
    p.setMeshControls(regions=p.cells, elemShape=TET, technique=FREE)
    p.setElementType(regions=(p.cells,), elemTypes=(mesh.ElemType(elemCode=C3D10, elemLibrary=STANDARD),))
    p.seedPart(size=hc, deviationFactor=0.05, minSizeFactor=0.05)
    near = [e for e in p.edges if math.hypot(e.pointOn[0][0], e.pointOn[0][2]) < r + 3.0 * rw
            and math.hypot(e.pointOn[0][0], e.pointOn[0][1]) > R - T - 1.0
            and e.pointOn[0][1] < R + 2.0 * rw]          # only edges at the joint (not the long brace seam line)
    # + the read-out lines: edges on the symmetry planes inside the partitioned joint zone
    have = set(e.index for e in near)
    for e in p.edges:
        x, y, z = e.pointOn[0]
        if (abs(x) < tol or abs(z) < tol) and y_low - 1.0 < y < y_top + 1.0 and z < z_far + 1.0 and e.index not in have:
            near.append(e); have.add(e.index)
    if near:
        p.seedEdgeBySize(edges=tuple(near), size=hf, deviationFactor=0.05, constraint=FINER)
    p.generateMesh()
    n_el = len(p.elements)
    log('    mesh: %d C3D10 elements, %d nodes (h at the weld %.2f mm, far %.1f mm, %d seeded edges near the weld)'
        % (n_el, len(p.nodes), hf, hc, len(near)))
    log('    (quarter model: the full joint would have about %d elements)' % (4 * n_el))
    if n_el == 0:
        raise RuntimeError('mesh failed')
    a.regenerate()
    inst = a.instances['JOINT-1']
    ends = [f for f in inst.faces if abs(abs(f.pointOn[0][2]) - L / 2.0) < tol]
    top = [f for f in inst.faces if abs(f.pointOn[0][1] - Hb) < tol]
    a.Set(name='CHORD_ENDS', faces=inst.faces.findAt(*[(f.pointOn[0],) for f in ends]))
    a.Surface(name='BRACE_END', side1Faces=inst.faces.findAt(*[(f.pointOn[0],) for f in top]))
    log('    supports: %d chord-end faces, %d brace-end faces' % (len(ends), len(top)))
    m.StaticStep(name='LOAD', previous='Initial')
    m.EncastreBC(name='FIX', createStepName='Initial', region=a.sets['CHORD_ENDS'])
    sx = [f for f in inst.faces if abs(f.pointOn[0][0]) < tol]
    sz = [f for f in inst.faces if abs(f.pointOn[0][2]) < tol]
    a.Set(name='SYM_X', faces=inst.faces.findAt(*[(f.pointOn[0],) for f in sx]))
    a.Set(name='SYM_Z', faces=inst.faces.findAt(*[(f.pointOn[0],) for f in sz]))
    m.XsymmBC(name='SYMX', createStepName='Initial', region=a.sets['SYM_X'])
    m.ZsymmBC(name='SYMZ', createStepName='Initial', region=a.sets['SYM_Z'])
    log('    symmetry: %d face(s) on x = 0, %d face(s) on z = 0' % (len(sx), len(sz)))
    m.Pressure(name='PULL', createStepName='LOAD', region=a.surfaces['BRACE_END'], magnitude=-SIG_NOM)
    m.fieldOutputRequests['F-Output-1'].setValues(variables=('S', 'U', 'RF'))
    return m, dict(T=T, d=d, t=t, R=R, r=r, Rm=Rm, rm=rm, L=L, Hb=Hb, rw=rw, hf=hf, hc=hc, n_el=n_el)


def picture(name, odb_or_model, fname, target=None, width=None):
    vp = session.viewports[session.currentViewportName]
    vp.setValues(displayedObject=odb_or_model)
    try:
        vp.partDisplay.setValues(mesh=ON)
    except Exception:
        pass
    vp.viewportAnnotationOptions.setValues(triad=OFF, title=OFF, state=OFF, compass=OFF, legend=ON)
    session.printOptions.setValues(vpDecorations=OFF, vpBackground=OFF, reduceColors=False)
    session.pngOptions.setValues(imageSize=(1600, 1200))
    try:
        session.graphicsOptions.setValues(backgroundStyle=SOLID, backgroundColor='#FFFFFF')
    except Exception:
        pass
    vp.view.setViewpoint(viewVector=(1.0, 0.8, 1.0), cameraUpVector=(0.0, 1.0, 0.0))
    vp.view.fitView()
    if target is not None:                       # look at the joint (the quarter model is off-centre)
        try:
            v = (1.0, 0.8, 1.0); n = math.sqrt(pysum(c * c for c in v)); dist = 20.0 * width
            vp.view.setValues(projection=PARALLEL, cameraTarget=target, width=width,
                              cameraPosition=tuple(target[i] + dist * v[i] / n for i in range(3)))
        except Exception as exc:
            log('    (joint view not set: %s)' % exc)
            vp.view.zoom(zoomFactor=3.0)
    else:
        vp.view.zoom(zoomFactor=3.0)
    session.printToFile(fileName=fname, format=PNG, canvasObjects=(vp,))


def line_data(name, g):
    """Outer-surface max principal stress along the 4 lines, as (distance from the weld toe, stress)."""
    odb = session.openOdb(name=name + '.odb', readOnly=True)
    try:
        inst = odb.rootAssembly.instances['JOINT-1']
        surf = set(n.label for n in inst.nodeSets['OUTER'].nodes)
        xyz = dict((n.label, n.coordinates) for n in inst.nodes if n.label in surf)
        fr = odb.steps['LOAD'].frames[-1]
        sp = fr.fieldOutputs['S'].getSubset(position=ELEMENT_NODAL).getScalarField(invariant=MAX_PRINCIPAL)
        acc = {}
        for v in sp.values:
            s_ = acc.setdefault(v.nodeLabel, [0.0, 0])
            s_[0] += v.data; s_[1] += 1
        smax = dict((k, s_[0] / s_[1]) for k, s_ in acc.items())
    finally:
        odb.close()
    R, r, T, hf = g['R'], g['r'], g['T'], g['hf']
    band = 0.6 * hf
    ysad = math.sqrt(R * R - r * r)
    lines = {'chord_saddle': [], 'chord_crown': [], 'brace_saddle': [], 'brace_crown': []}
    for k, (x, y, z) in xyz.items():
        if k not in smax:
            continue
        dc = math.hypot(x, y)          # distance from the chord axis
        db = math.hypot(x, z)          # distance from the brace axis
        # TOE_TOL: a node is 'on the plain tube' within 0.05 mm. Run 3 used 0.5 mm, which accepted fillet nodes up to
        # sqrt(2 * 20.8 * 0.5) = 4.6 mm before the true weld toe.
        on_chord = abs(dc - R) < TOE_TOL and db > r and y > 0.0  # top half only (run 3: the chord BOTTOM line got in)
        on_brace = abs(db - r) < TOE_TOL and y > ysad - 1.0
        on_weld = dc > R + 0.5 and db > r + 0.5 and db < r + 3.0 * g['rw'] and y > 0
        if abs(z) < band and x > 0:                                   # saddle plane, +x side
            if on_chord and y < ysad + 1.0:
                lines['chord_saddle'].append((R * (math.atan2(ysad, r) - math.atan2(y, x)), smax[k], 'c'))
            if on_brace:
                lines['brace_saddle'].append((y - ysad, smax[k], 'b'))
        if abs(x) < band and z > 0:                                   # crown plane, +z side
            if on_chord:
                lines['chord_crown'].append((z - r, smax[k], 'c'))
            if on_brace:
                lines['brace_crown'].append((y - R, smax[k], 'b'))
    out = {}
    for key, pts in lines.items():
        pts.sort()
        # the weld toe = the first node on the plain tube beyond the fillet: shift so that the toe is at 0
        toe = pymin([p_[0] for p_ in pts]) if pts else 0.0
        log('    %-13s weld toe found %.2f mm from the brace-chord intersection line' % (key, toe))
        out[key] = [(p_[0] - toe, p_[1]) for p_ in pts if p_[0] >= toe - 1e-6]
    return out


def value_at(data, s):
    for i in range(len(data) - 1):
        if data[i][0] <= s <= data[i + 1][0]:
            f = (s - data[i][0]) / (data[i + 1][0] - data[i][0]) if data[i + 1][0] > data[i][0] else 0.0
            return data[i][1] + f * (data[i + 1][1] - data[i][1])
    return float('nan')


def hotspot(lines, g):
    rm, t, Rm, T = g['rm'], g['t'], g['Rm'], g['T']
    a = 0.2 * math.sqrt(rm * t)
    b = {'brace_saddle': 0.65 * math.sqrt(rm * t), 'brace_crown': 0.65 * math.sqrt(rm * t),
         'chord_crown': 0.4 * (rm * t * Rm * T) ** 0.25, 'chord_saddle': math.pi * Rm / 36.0}
    out = {}
    for key, data in lines.items():
        sa, sb = value_at(data, a), value_at(data, b[key])
        out[key] = (sa + (sa - sb) * a / (b[key] - a)) / SIG_NOM
    return out, a, b


def main():
    if not os.path.exists(WORK):
        os.makedirs(WORK)
    os.chdir(WORK)
    log('=' * 100)
    log('Case 06 L5 solid T-joint with weld, stage %s, started %s, %d cores, refine %g'
        % (STAGE, time.strftime('%Y-%m-%d %H:%M'), NUM_CPUS, REFINE))
    if not os.path.exists('tjs_summary.csv'):
        with open('tjs_summary.csv', 'w') as f:
            f.write('joint,beta,gamma,tau,elements,h_weld_mm,' + ','.join(
                '%s_Eft,%s_FE' % (k, k) for k in ('chord_saddle', 'chord_crown', 'brace_saddle', 'brace_crown')) +
                ',wall_s\n')
    for (name, beta, gamma, tau) in JOINTS:
        t0 = time.time()
        log('-- %s (beta %.2f, gamma %.0f, tau %.2f)' % (name, beta, gamma, tau))
        try:
            m, g = build(name, beta, gamma, tau)
        except Exception as exc:
            log('    BUILD FAILED: %s' % exc)
            continue
        mdb.saveAs(pathName=name + '_model.cae')
        try:
            picture(name, m.parts['JOINT'], name + '_mesh.png', target=(0.5 * g['r'], g['R'], 0.5 * g['r']),
                    width=3.0 * g['d'])
        except Exception as exc:
            log('    (mesh picture failed: %s)' % exc)
        if STAGE == 'GEOM':
            log('    GEOM stage: model built and meshed (%.0f s). Not run.' % (time.time() - t0))
            continue
        if not (os.path.exists(name + '.odb') and os.path.exists(name + '.sta') and not os.path.exists(name + '.lck')
                and 'COMPLETED SUCCESSFULLY' in open(name + '.sta').read()):
            j = mdb.Job(name=name, model=name, numCpus=NUM_CPUS, numDomains=NUM_CPUS, memory=80,
                        memoryUnits=PERCENTAGE)
            j.submit(consistencyChecking=OFF)
            j.waitForCompletion()
        if not (os.path.exists(name + '.sta') and 'COMPLETED SUCCESSFULLY' in open(name + '.sta').read()):
            log('    JOB FAILED (see %s.dat / %s.msg)' % (name, name))
            continue
        lines = line_data(name, g)
        if not os.path.exists('tjs_paths.csv'):
            with open('tjs_paths.csv', 'w') as f:
                f.write('joint,line,distance_from_toe_mm,max_principal_MPa\n')
        with open('tjs_paths.csv', 'a') as f:
            for key, data in lines.items():
                for s_, v in data:
                    f.write('%s,%s,%.3f,%.3f\n' % (name, key, s_, v))
        hs, a, b = hotspot(lines, g)
        ef = efthymiou(beta, gamma, tau, ALPHA)
        for key in ('chord_saddle', 'chord_crown', 'brace_saddle', 'brace_crown'):
            log('    %-13s SCF FE %.3f   Efthymiou %.3f   FE/Eft %.2f   (%d points on the line, read-out %.1f / %.1f mm)'
                % (key, hs[key], ef[key], hs[key] / ef[key], len(lines[key]), a, b[key]))
        with open('tjs_summary.csv', 'a') as f:
            f.write('%s,%.2f,%.1f,%.2f,%d,%.2f,' % (name, beta, gamma, tau, g['n_el'], g['hf']) + ','.join(
                '%.4f,%.4f' % (ef[k], hs[k]) for k in ('chord_saddle', 'chord_crown', 'brace_saddle', 'brace_crown')) +
                ',%.0f\n' % (time.time() - t0))
    log('Finished %s' % time.strftime('%Y-%m-%d %H:%M'))


main()
