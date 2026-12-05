# -*- coding: utf-8 -*-
"""
Case 06 - Tubular T-joint: stress concentration factor (SCF) against the Efthymiou equations (DNV-RP-C203)

WHAT IT DOES (for each joint shape in JOINTS)
  1. Builds a shell model of a welded tubular T-joint: a horizontal chord (main tube) and a vertical brace
     (side tube) at 90 degrees. Mid-surface geometry, weld not modelled (DNV-RP-C203 allows thick-shell
     models without the weld).
  2. Chord ends fully fixed, brace pulled at its end with an axial force that gives a nominal brace stress
     of 100 MPa.
  3. Linear static analysis (runs with a linear-only licence).
  4. Writes, along the four classic lines (chord saddle, chord crown, brace saddle, brace crown), the largest
     principal stress on the OUTER surface against the distance from the brace-chord intersection.
     The hot-spot stress (extrapolation to the weld toe) is done afterwards in Python, with the read-out
     distances of DNV-RP-C203 Section 4.2.
  5. Writes the Efthymiou SCFs (DNV-RP-C203 Appendix B, Table B-1, axial load, chord ends fixed, eqs 1-4)
     for the same joint, so the two can be compared.

Geometry symbols (DNV-RP-C203): D, T = chord outer diameter and wall; d, t = brace outer diameter and wall;
  beta = d/D, gamma = D/(2T), tau = t/T, alpha = 2L/D (L = chord length), theta = 90 deg.
Units: mm, N, MPa.

Choose joints with the environment variable TJ_RUNS (comma-separated names, empty = all), cores with TJ_CPUS.
Results: results_tjoint/  (tjoint_summary.csv, tjoint_paths.csv, run_log.txt, <joint>.png)
"""
from __future__ import print_function
import os
import math
import time
from abaqus import mdb, session
from abaqusConstants import *
from caeModules import *
from driverUtils import executeOnCaeStartup
executeOnCaeStartup()
import mesh

# =====================================================================
# SETTINGS
# =====================================================================
D = 1000.0              # chord outer diameter, mm
ALPHA = 16.0            # alpha = 2L/D  (>= 12, so the short-chord factor F1 = 1)
E_MOD, NU = 210000.0, 0.3
SIG_NOM = 100.0         # nominal axial stress in the brace, MPa
BRACE_LEN = 3.0         # brace length above the chord surface, in brace diameters
NUM_CPUS = int(os.environ.get('TJ_CPUS', '2'))
LOAD = os.environ.get('TJ_LOAD', 'AXIAL').strip().upper()   # AXIAL, IPB (in-plane bending), OPB (out-of-plane bending)
MESH_REFINE = float(os.environ.get('TJ_REFINE', '1.0'))   # 2.0 = elements half as big (mesh check)
WORK_DIR = 'results_tjoint' + ('' if LOAD == 'AXIAL' else '_' + LOAD) + ('' if MESH_REFINE == 1.0 else '_fine%g' % MESH_REFINE)
REUSE = True
# (name, beta, gamma, tau)  - all inside the validity range of Table B-1
JOINTS = [
    ('J1_b04_g12_t05', 0.4, 12.0, 0.5),
    ('J2_b06_g12_t05', 0.6, 12.0, 0.5),
    ('J3_b08_g12_t05', 0.8, 12.0, 0.5),
    ('J4_b06_g20_t05', 0.6, 20.0, 0.5),
    ('J5_b06_g24_t05', 0.6, 24.0, 0.5),
    ('J6_b06_g12_t10', 0.6, 12.0, 1.0),
    ('J7_b04_g20_t07', 0.4, 20.0, 0.7),
    ('J8_b08_g20_t07', 0.8, 20.0, 0.7),
    ('J9_b06_g16_t07', 0.6, 16.0, 0.7),
]
_sel = [x.strip() for x in os.environ.get('TJ_RUNS', '').split(',') if x.strip()]
if _sel:
    JOINTS = [j for j in JOINTS if j[0] in _sel]


def log(msg):
    print(msg)
    with open('run_log.txt', 'a') as f:
        f.write(msg + '\n')


def efthymiou(beta, gamma, tau, alpha, theta_deg=90.0):
    """DNV-RP-C203 Table B-1, simple T/Y joint. AXIAL: chord ends fixed, eqs (1)-(4), F1 = 1 for alpha >= 12.
    IPB: eqs (8) chord crown, (9) brace crown.  OPB: eqs (10) chord saddle, (11) brace saddle (F3 = 1 for alpha >= 12).
    Locations not covered by the load case are returned as nan."""
    s = math.sin(math.radians(theta_deg))
    nan = float('nan')
    if LOAD == 'IPB':
        cc = 1.45 * beta * tau ** 0.85 * gamma ** (1.0 - 0.68 * beta) * s ** 0.7
        bc = 1.0 + 0.65 * beta * tau ** 0.4 * gamma ** (1.09 - 0.77 * beta) * s ** (0.06 * gamma - 1.16)
        return {'chord_saddle': nan, 'chord_crown': cc, 'brace_saddle': nan, 'brace_crown': bc}
    if LOAD == 'OPB':
        f3 = 1.0
        if alpha < 12.0:
            f3 = 1.0 - 0.55 * beta ** 1.8 * gamma ** 0.16 * math.exp(-0.49 * gamma ** -0.89 * alpha ** 1.8)
        cs = gamma * tau * beta * (1.7 - 1.05 * beta ** 3) * s ** 1.6 * f3
        bs = tau ** -0.54 * gamma ** -0.05 * (0.99 - 0.47 * beta + 0.08 * beta ** 4) * cs
        return {'chord_saddle': cs, 'chord_crown': nan, 'brace_saddle': bs, 'brace_crown': nan}
    f1 = 1.0
    if alpha < 12.0:
        f1 = 1.0 - (0.83 * beta - 0.56 * beta ** 2 - 0.02) * gamma ** 0.23 * \
            math.exp(-0.21 * gamma ** -1.16 * alpha ** 2.5)
    cs = gamma * tau ** 1.1 * (1.11 - 3.0 * (beta - 0.52) ** 2) * s ** 1.6 * f1
    cc = gamma ** 0.2 * tau * (2.65 + 5.0 * (beta - 0.65) ** 2) + tau * beta * (0.25 * alpha - 3.0) * s
    bs = (1.3 + gamma * tau ** 0.52 * alpha ** 0.1 * (0.187 - 1.25 * beta ** 1.1 * (beta - 0.96))
          * s ** (2.7 - 0.01 * alpha)) * f1
    bc = 3.0 + gamma ** 1.2 * (0.12 * math.exp(-4.0 * beta) + 0.011 * beta ** 2 - 0.045) + \
        beta * tau * (0.1 * alpha - 1.2)
    return {'chord_saddle': cs, 'chord_crown': cc, 'brace_saddle': bs, 'brace_crown': bc}


def find_faces(p, pred):
    pts = [(f.pointOn[0],) for f in p.faces if pred(f.pointOn[0])]
    return p.faces.findAt(*pts) if pts else None


def find_edges(p, pred):
    pts = [(e.pointOn[0],) for e in p.edges if pred(e.pointOn[0])]
    return p.edges.findAt(*pts) if pts else None


def build(name, beta, gamma, tau):
    T = D / (2.0 * gamma)
    d = beta * D
    t = tau * T
    Rm, rm = (D - T) / 2.0, (d - t) / 2.0          # mid-surface radii
    L = ALPHA * D / 2.0
    Hb = D / 2.0 + BRACE_LEN * d                    # brace end height above the chord axis
    W = 0.5 * d                                      # width of the refined zone around the joint
    tol = 1.0
    if name in mdb.models.keys():
        del mdb.models[name]
    m = mdb.Model(name=name)
    sk = m.ConstrainedSketch(name='chord', sheetSize=4.0 * D)
    sk.CircleByCenterPerimeter(center=(0.0, 0.0), point1=(Rm, 0.0))
    pc = m.Part(name='CHORD', dimensionality=THREE_D, type=DEFORMABLE_BODY)
    pc.BaseShellExtrude(sketch=sk, depth=L)
    sk2 = m.ConstrainedSketch(name='brace', sheetSize=4.0 * D)
    sk2.CircleByCenterPerimeter(center=(0.0, 0.0), point1=(rm, 0.0))
    pb = m.Part(name='BRACE', dimensionality=THREE_D, type=DEFORMABLE_BODY)
    pb.BaseShellExtrude(sketch=sk2, depth=Hb)
    a = m.rootAssembly
    a.DatumCsysByDefault(CARTESIAN)
    ic = a.Instance(name='C', part=pc, dependent=ON)
    a.translate(instanceList=('C',), vector=(0.0, 0.0, -L / 2.0))     # chord axis = z, from -L/2 to +L/2
    ib = a.Instance(name='B', part=pb, dependent=ON)
    a.rotate(instanceList=('B',), axisPoint=(0.0, 0.0, 0.0), axisDirection=(1.0, 0.0, 0.0), angle=-90.0)
    ymax = max([e.pointOn[0][1] for e in ib.edges])
    if ymax < 0.5 * Hb:                                                  # brace must point to +y
        a.rotate(instanceList=('B',), axisPoint=(0.0, 0.0, 0.0), axisDirection=(1.0, 0.0, 0.0), angle=180.0)
    a.InstanceFromBooleanMerge(name='JOINT', instances=(a.instances['C'], a.instances['B']),
                               keepIntersections=ON, originalInstances=DELETE, domain=GEOMETRY)
    p = m.parts['JOINT']
    log('    merged part: %d faces, %d edges' % (len(p.faces), len(p.edges)))

    on_chord = lambda q: abs(math.hypot(q[0], q[1]) - Rm) < tol
    on_brace = lambda q: abs(math.hypot(q[0], q[2]) - rm) < tol
    # remove the brace part inside the chord and the chord patch inside the brace
    rem = find_faces(p, lambda q: (on_brace(q) and math.hypot(q[0], q[1]) < Rm - tol) or
                     (on_chord(q) and q[1] > 0.0 and math.hypot(q[0], q[2]) < rm - tol))
    n_rem = len(rem) if rem else 0
    if n_rem != 2:
        raise RuntimeError('expected to remove 2 faces (brace inside chord, chord inside brace), found %d '
                           '(faces in the merged part: %d)' % (n_rem, len(p.faces)))
    p.RemoveFaces(faceList=rem, deleteCells=False)
    log('    after removing the inside pieces: %d faces, %d edges' % (len(p.faces), len(p.edges)))
    try:
        chk = p.checkGeometry(detailed=ON, reportFacetErrors=ON, level=20)
        log('    geometry check: %s' % (chk,))
    except Exception as exc:
        log('    (geometry check not available: %s)' % exc)
    # partitions: refined zone around the joint
    for plane, off, which in ((XYPLANE, rm + W, 'chord'), (XYPLANE, -(rm + W), 'chord'), (XZPLANE, Rm + W, 'brace')):
        dp = p.DatumPlaneByPrincipalPlane(principalPlane=plane, offset=off)
        fs = find_faces(p, on_chord if which == 'chord' else (lambda q: on_brace(q) and not on_chord(q)))
        try:
            p.PartitionFaceByDatumPlane(datumPlane=p.datums[dp.id], faces=fs)
        except Exception as exc:
            log('    (partition at %s offset %.0f skipped: %s)' % (which, off, exc))
    # material and sections
    mat = m.Material(name='STEEL')
    mat.Elastic(table=((E_MOD, NU),))
    m.HomogeneousShellSection(name='SEC_CHORD', material='STEEL', thickness=T, numIntPts=5,
                              integrationRule=SIMPSON, preIntegrate=OFF, idealization=NO_IDEALIZATION,
                              poissonDefinition=DEFAULT, thicknessType=UNIFORM)
    m.HomogeneousShellSection(name='SEC_BRACE', material='STEEL', thickness=t, numIntPts=5,
                              integrationRule=SIMPSON, preIntegrate=OFF, idealization=NO_IDEALIZATION,
                              poissonDefinition=DEFAULT, thicknessType=UNIFORM)
    fc = find_faces(p, on_chord)
    fb = find_faces(p, lambda q: on_brace(q) and not on_chord(q))
    p.Set(name='CHORD', faces=fc)
    p.Set(name='BRACE', faces=fb)
    if len(fc) + len(fb) != len(p.faces):
        raise RuntimeError('face sorting failed: chord %d + brace %d != %d' % (len(fc), len(fb), len(p.faces)))
    p.SectionAssignment(region=p.sets['CHORD'], sectionName='SEC_CHORD', offsetType=MIDDLE_SURFACE)
    p.SectionAssignment(region=p.sets['BRACE'], sectionName='SEC_BRACE', offsetType=MIDDLE_SURFACE)
    # mesh: fine at the intersection, medium at the partition rings, coarse far away
    hf = max(min(t, T) / 3.0, 3.0) / MESH_REFINE
    hm = 3.0 * hf
    hc = max(D / 40.0 / MESH_REFINE, 3.0 * hm)
    p.seedPart(size=hc, deviationFactor=0.05, minSizeFactor=0.05)
    rings = find_edges(p, lambda q: (on_chord(q) and abs(abs(q[2]) - (rm + W)) < tol) or
                       (on_brace(q) and abs(q[1] - (Rm + W)) < tol))
    if rings:
        p.seedEdgeBySize(edges=rings, size=hm, deviationFactor=0.05, constraint=FINER)
    inter = find_edges(p, lambda q: on_chord(q) and on_brace(q))
    if not inter:
        raise RuntimeError('intersection edge not found')
    p.seedEdgeBySize(edges=inter, size=hf, deviationFactor=0.05, constraint=FINER)
    p.setMeshControls(regions=p.faces, elemShape=QUAD_DOMINATED, technique=FREE)
    p.setElementType(regions=(p.faces,), elemTypes=(mesh.ElemType(elemCode=S4R, elemLibrary=STANDARD),
                                                    mesh.ElemType(elemCode=S3R, elemLibrary=STANDARD)))
    # Mesh face by face, and check that EVERY face got elements (test 2: one plain chord end piece stayed
    # empty without any error message, so that chord end was missing). Fall-backs: sweep, structured, triangles.
    for i in range(len(p.faces)):
        q = p.faces[i].pointOn[0]
        reg = p.faces[i:i + 1]
        tries = [('free quad', None), ('sweep', (QUAD, SWEEP)), ('structured', (QUAD, STRUCTURED)),
                 ('free triangles', (TRI, FREE))]
        used = None
        for label, ctl in tries:
            try:
                if ctl:
                    p.deleteMesh(regions=reg)
                    p.setMeshControls(regions=reg, elemShape=ctl[0], technique=ctl[1])
                p.generateMesh(regions=reg)
            except Exception as exc:
                log('      face %d (%.0f, %.0f, %.0f): %s failed: %s' % (i, q[0], q[1], q[2], label, exc))
                continue
            if len(p.faces[i].getElements()) > 0:
                used = label
                break
        log('      face %d (%.0f, %.0f, %.0f): %d elements (%s)'
            % (i, q[0], q[1], q[2], len(p.faces[i].getElements()), used or 'NOT MESHED'))
        if used is None:
            mdb.saveAs(pathName='debug_' + name)
            raise RuntimeError('face %d could not be meshed - model saved as debug_%s.cae' % (i, name))
    n_el = len(p.elements)
    # assembly, BCs, load
    a = m.rootAssembly
    a.regenerate()
    inst = a.Instance(name='JOINT-1', part=p, dependent=ON) if 'JOINT-1' not in a.instances.keys() \
        else a.instances['JOINT-1']
    ends = inst.edges.findAt(*[(e.pointOn[0],) for e in inst.edges if abs(abs(e.pointOn[0][2]) - L / 2.0) < tol])
    top = inst.edges.findAt(*[(e.pointOn[0],) for e in inst.edges if abs(e.pointOn[0][1] - Hb) < tol])
    a.Set(name='CHORD_ENDS', edges=ends)
    a.Set(name='BRACE_END', edges=top)
    zs = [nd.coordinates[2] for nd in a.sets['CHORD_ENDS'].nodes]
    if not zs or min(zs) > -L / 2.0 + tol or max(zs) < L / 2.0 - tol or len(a.sets['BRACE_END'].nodes) == 0:
        raise RuntimeError('supports not complete: chord-end nodes %d (z from %s to %s), brace-end nodes %d'
                           % (len(zs), min(zs) if zs else '-', max(zs) if zs else '-', len(a.sets['BRACE_END'].nodes)))
    log('    supports: %d nodes at the two chord ends, %d nodes at the brace end'
        % (len(zs), len(a.sets['BRACE_END'].nodes)))
    rp = a.ReferencePoint(point=(0.0, Hb, 0.0))
    a.Set(name='RP', referencePoints=(a.referencePoints[rp.id],))
    m.Coupling(name='BRACE_COUPLING', controlPoint=a.sets['RP'], surface=a.sets['BRACE_END'],
               influenceRadius=WHOLE_SURFACE, couplingType=KINEMATIC, u1=ON, u2=ON, u3=ON, ur1=ON, ur2=ON, ur3=ON)
    m.StaticStep(name='LOAD', previous='Initial')
    m.EncastreBC(name='FIX_CHORD', createStepName='Initial', region=a.sets['CHORD_ENDS'])
    area = math.pi * ((d / 2.0) ** 2 - (d / 2.0 - t) ** 2)              # brace cross-section (outer d)
    zmod = math.pi * (d ** 4 - (d - 2.0 * t) ** 4) / (32.0 * d)       # brace section modulus (outer d)
    if LOAD == 'IPB':      # bending in the plane of the joint (brace y, chord z): moment about x
        P = SIG_NOM * zmod
        m.Moment(name='BEND', createStepName='LOAD', region=a.sets['RP'], cm1=P)
    elif LOAD == 'OPB':    # bending out of that plane: moment about z (the chord axis)
        P = SIG_NOM * zmod
        m.Moment(name='BEND', createStepName='LOAD', region=a.sets['RP'], cm3=P)
    else:
        P = SIG_NOM * area
        m.ConcentratedForce(name='PULL', createStepName='LOAD', region=a.sets['RP'], cf2=P)
    m.fieldOutputRequests['F-Output-1'].setValues(variables=('S', 'U', 'RF'))
    geo = dict(T=T, d=d, t=t, Rm=Rm, rm=rm, L=L, Hb=Hb, P=P, area=area, n_el=n_el, hf=hf, hm=hm, hc=hc)
    return m, geo


def run_job(name):
    if REUSE and os.path.exists(name + '.odb') and os.path.exists(name + '.sta') and not os.path.exists(name + '.lck'):
        log('    (job %s already finished - result reused)' % name)
        return True
    j = mdb.Job(name=name, model=name, numCpus=NUM_CPUS, numDomains=NUM_CPUS, memory=80, memoryUnits=PERCENTAGE)
    j.submit(consistencyChecking=OFF)
    j.waitForCompletion()
    ok = os.path.exists(name + '.sta') and 'COMPLETED SUCCESSFULLY' in open(name + '.sta').read()
    return ok


def post(name, geo):
    """Outer-surface max principal stress along the 4 hot-spot lines."""
    Rm, rm = geo['Rm'], geo['rm']
    odb = session.openOdb(name=name + '.odb', readOnly=True)
    try:
        fr = odb.steps['LOAD'].frames[-1]
        inst = odb.rootAssembly.instances['JOINT-1']
        xyz = dict((n.label, n.coordinates) for n in inst.nodes)
        info = {}
        for el in inst.elements:
            pts = [xyz[k] for k in el.connectivity]
            c = [sum([q[i] for q in pts]) / len(pts) for i in range(3)]
            a1 = [pts[1][i] - pts[0][i] for i in range(3)]
            a2 = [pts[-1][i] - pts[0][i] for i in range(3)]
            n = (a1[1] * a2[2] - a1[2] * a2[1], a1[2] * a2[0] - a1[0] * a2[2], a1[0] * a2[1] - a1[1] * a2[0])
            dc = abs(math.hypot(c[0], c[1]) - Rm)
            db = abs(math.hypot(c[0], c[2]) - rm)
            if dc <= db:
                kind, out = 'chord', (c[0], c[1], 0.0)
            else:
                kind, out = 'brace', (c[0], 0.0, c[2])
            top_is_outer = (n[0] * out[0] + n[1] * out[1] + n[2] * out[2]) > 0.0
            size = math.sqrt(0.5 * math.sqrt(n[0] ** 2 + n[1] ** 2 + n[2] ** 2) * (2.0 if len(pts) == 4 else 1.0))
            info[el.label] = (kind, c, top_is_outer, size)
        try:
            vals = fr.fieldOutputs['RF'].getSubset(region=odb.rootAssembly.nodeSets['CHORD_ENDS']).values
            rsum = [sum([v.data[k] for v in vals]) for k in range(3)]
            if LOAD == 'AXIAL':
                log('    check: chord-end reactions sum to %.4g N (applied %.4g N, should be equal and opposite)'
                    % (rsum[1], geo['P']))
            else:
                log('    check: chord-end reaction forces %.3g / %.3g / %.3g N (should be close to 0 for a pure moment of %.4g Nmm)'
                    % (rsum[0], rsum[1], rsum[2], geo['P']))
        except Exception as exc:
            log('    (reaction check skipped: %s)' % exc)
        s1 = {}
        for v in fr.fieldOutputs['S'].getSubset(region=inst).values:
            s1.setdefault(v.elementLabel, {})[v.sectionPoint.number] = v.maxPrincipal
        ys = math.sqrt(Rm ** 2 - rm ** 2)
        phis = math.asin(rm / Rm)
        rows = []
        for lab, (kind, c, top_out, size) in info.items():
            if lab not in s1 or len(s1[lab]) < 2:
                continue
            sp = sorted(s1[lab].keys())
            outer = s1[lab][sp[-1]] if top_out else s1[lab][sp[0]]
            inner = s1[lab][sp[0]] if top_out else s1[lab][sp[-1]]
            band = 0.6 * size
            x, y, z = c
            if kind == 'chord' and abs(z) < band and y > 0.0:              # chord saddle: around the chord, plane z = 0
                phi = math.atan2(abs(x), y)
                sdist = Rm * (phi - phis)
                if 0.0 < sdist < 0.6 * geo['d']:
                    rows.append(('chord_saddle', '+x' if x > 0 else '-x', sdist, outer, inner, lab))
            if kind == 'chord' and abs(x) < band and y > 0.0 and abs(z) > rm:   # chord crown: along the chord axis
                sdist = abs(z) - rm
                if sdist < 0.6 * geo['d']:
                    rows.append(('chord_crown', '+z' if z > 0 else '-z', sdist, outer, inner, lab))
            if kind == 'brace' and abs(z) < band:                          # brace saddle
                sdist = y - ys
                if 0.0 < sdist < 0.6 * geo['d']:
                    rows.append(('brace_saddle', '+x' if x > 0 else '-x', sdist, outer, inner, lab))
            if kind == 'brace' and abs(x) < band:                          # brace crown
                sdist = y - Rm
                if 0.0 < sdist < 0.6 * geo['d']:
                    rows.append(('brace_crown', '+z' if z > 0 else '-z', sdist, outer, inner, lab))
        rows.sort()
        # largest outer principal stress near the intersection (anywhere) - a rough first look
        peak = {'chord': 0.0, 'brace': 0.0}
        for lab, (kind, c, top_out, size) in info.items():
            if lab in s1 and len(s1[lab]) >= 2:
                sp = sorted(s1[lab].keys())
                peak[kind] = max(peak[kind], s1[lab][sp[-1]] if top_out else s1[lab][sp[0]])
        return rows, peak
    finally:
        odb.close()


def picture(name):
    try:
        odb = session.openOdb(name=name + '.odb', readOnly=True)
        vp = session.viewports[session.currentViewportName]
        vp.setValues(displayedObject=odb, width=200.0, height=150.0)
        vp.odbDisplay.display.setValues(plotState=(CONTOURS_ON_DEF,))
        vp.odbDisplay.setPrimaryVariable(variableLabel='S', outputPosition=INTEGRATION_POINT,
                                         refinement=(INVARIANT, 'Max. Principal'))
        vp.odbDisplay.commonOptions.setValues(visibleEdges=FREE, deformationScaling=UNIFORM, uniformScaleFactor=1.0)
        vp.viewportAnnotationOptions.setValues(triad=OFF, title=OFF, state=OFF, compass=OFF)
        vp.view.setViewpoint(viewVector=(1.0, 0.8, 1.0), cameraUpVector=(0.0, 1.0, 0.0))
        vp.view.fitView()
        session.printOptions.setValues(vpDecorations=OFF, reduceColors=False)
        session.pngOptions.setValues(imageSize=(1600, 1200))
        session.printToFile(fileName=name, format=PNG, canvasObjects=(vp,))
        odb.close()
    except Exception as exc:
        log('    (picture not made: %s)' % exc)


def main():
    if not os.path.exists(WORK_DIR):
        os.makedirs(WORK_DIR)
    os.chdir(WORK_DIR)
    log('Case 06 - tubular T-joint SCF, load %s, %s, %d core(s), mesh refinement %.1f, joints: %s'
        % (LOAD, time.strftime('%Y-%m-%d %H:%M'), NUM_CPUS, MESH_REFINE, ', '.join([j[0] for j in JOINTS])))
    new_sum = not os.path.exists('tjoint_summary.csv')
    new_path = not os.path.exists('tjoint_paths.csv')
    for (name, beta, gamma, tau) in JOINTS:
        t0 = time.time()
        try:
            ef = efthymiou(beta, gamma, tau, ALPHA)
            m, g = build(name, beta, gamma, tau)
            log('%s: beta %.2f gamma %.1f tau %.2f -> D %.0f T %.1f d %.0f t %.1f mm, %d elements '
                '(sizes %.1f / %.1f / %.1f mm), P = %.4g N'
                % (name, beta, gamma, tau, D, g['T'], g['d'], g['t'], g['n_el'], g['hf'], g['hm'], g['hc'], g['P']))
            ok = run_job(name)
            if not ok:
                log('    job did not complete - see %s.msg / %s.dat' % (name, name))
                continue
            rows, peak = post(name, g)
            picture(name)
            with open('tjoint_paths.csv', 'a') as f:
                if new_path:
                    f.write('joint,line,side,s_mm,s1_outer_MPa,s1_inner_MPa,element\n')
                    new_path = False
                for r in rows:
                    f.write('%s,%s,%s,%.3f,%.4f,%.4f,%d\n' % ((name,) + r))
            with open('tjoint_summary.csv', 'a') as f:
                if new_sum:
                    f.write('joint,beta,gamma,tau,alpha,D_mm,T_mm,d_mm,t_mm,elements,h_fine_mm,P_N,sig_nom_MPa,'
                            'Eft_chord_saddle,Eft_chord_crown,Eft_brace_saddle,Eft_brace_crown,'
                            'peak_outer_chord_over_nom,peak_outer_brace_over_nom,wall_s\n')
                    new_sum = False
                f.write('%s,%.2f,%.1f,%.2f,%.1f,%.1f,%.3f,%.1f,%.3f,%d,%.2f,%.6g,%.1f,%.4f,%.4f,%.4f,%.4f,%.4f,%.4f,%.0f\n'
                        % (name, beta, gamma, tau, ALPHA, D, g['T'], g['d'], g['t'], g['n_el'], g['hf'], g['P'],
                           SIG_NOM, ef['chord_saddle'], ef['chord_crown'], ef['brace_saddle'], ef['brace_crown'],
                           peak['chord'] / SIG_NOM, peak['brace'] / SIG_NOM, time.time() - t0))
            log('    Efthymiou SCF: chord saddle %.2f, chord crown %.2f, brace saddle %.2f, brace crown %.2f'
                % (ef['chord_saddle'], ef['chord_crown'], ef['brace_saddle'], ef['brace_crown']))
            log('    FE peak outer principal / nominal (no extrapolation, first look): chord %.2f, brace %.2f; '
                '%d path points written' % (peak['chord'] / SIG_NOM, peak['brace'] / SIG_NOM, len(rows)))
        except Exception as exc:
            log('    %s FAILED: %s' % (name, exc))
        finally:
            if name in mdb.models.keys():
                del mdb.models[name]
    log('Done. Results in %s' % os.path.abspath('.'))


main()
