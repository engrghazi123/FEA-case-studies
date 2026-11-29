# -*- coding: utf-8 -*-
"""
AI-assisted FEA - Case study #1
Plate with a central hole under tension: FE stress concentration factor
versus textbook values, with an automatic mesh convergence study.

HOW TO RUN (Abaqus Command window, inside this job folder), or double-click run_case01.bat:
    abaqus cae noGUI=plate_hole_mesh_study.py

WHAT IT DOES
  1. Builds a quarter model of the plate (2D plane stress, two symmetry lines).
  2. Splits the plate into 3 four-sided regions, so the mesh is a clean
     structured mesh that gets finer close to the hole.
  3. Runs the same model with finer and finer meshes (list N45_LIST below).
  4. For every run it reads the peak stress at the edge of the hole and
     computes the stress concentration factor Kt.
  5. Compares Kt with two textbook formulas (Peterson / Heywood).
  6. Checks equilibrium: the sum of reaction forces must equal the load.
  7. Writes everything to  mesh_study_results.csv  and  summary.txt,
     saves a picture of the stress (S22) for every run, and saves the .cae.

UNITS: N, mm, MPa (consistent).

Works with Python 2 (Abaqus 2016-2023) and Python 3 (Abaqus 2024 and newer).
"""
from __future__ import print_function

import os
import math
import time

from abaqus import mdb, session
from abaqusConstants import *
from caeModules import *          # loads part, material, step, load, mesh, job, ... modules
from driverUtils import executeOnCaeStartup
executeOnCaeStartup()
import mesh

# =====================================================================
# USER SETTINGS - change only this block
# =====================================================================
W = 100.0          # full plate width (mm), across the load
L = 300.0          # full plate length (mm), along the load (keep L >= 3*W)
D = 20.0           # hole diameter (mm)
T = 1.0            # plate thickness (mm)
SIGMA = 100.0      # remote tensile stress on the plate end (MPa)

E_MOD = 210000.0   # Young's modulus (MPa), steel
NU = 0.3           # Poisson's ratio

ELEM_TYPE = 'CPS8R'   # 'CPS8R' (8-node, recommended), 'CPS8', 'CPS4R', 'CPS4'

# Number of elements on EACH 45-degree part of the hole edge.
# (The quarter hole edge therefore has 2 x this number of elements.)
N45_LIST = [2, 3, 4, 6, 8, 12, 16, 24]

RADIAL_FACTOR = 2     # elements in the radial direction = RADIAL_FACTOR * n45
BIAS_RATIO = 8.0      # radial elements: largest / smallest size (small at hole)
CONV_TOL_PCT = 0.5    # mesh is "converged" when Kt is within this (%) of the finest mesh

NUM_CPUS = 1
WORK_DIR = 'results'          # results go into a 'results' sub-folder next to this script
SAVE_PICTURES = True
# =====================================================================

MODEL = 'PlateHole'
PART = 'PLATE'
INST = 'PLATE-1'

R = D / 2.0          # hole radius
A = W / 2.0          # half width  (x direction)
B = L / 2.0          # half length (y direction, load direction)
C45 = R / math.sqrt(2.0)
TOL = 1.0e-3 * R


# ---------------------------------------------------------------------
# Textbook values (net-section stress concentration factor)
# ---------------------------------------------------------------------
def kt_net_peterson(dw):
    """Peterson's Stress Concentration Factors (Howland data fit),
    finite-width plate with a central hole in tension, Kt based on the
    net section. Check against your own copy of Peterson before posting."""
    return 3.00 - 3.13 * dw + 3.66 * dw ** 2 - 1.53 * dw ** 3


def kt_net_heywood(dw):
    """Heywood formula, finite-width plate with a central hole."""
    return 2.0 + (1.0 - dw) ** 3


def log(msg):
    print(msg)
    with open('study_log.txt', 'a') as f:
        f.write(msg + '\n')


# ---------------------------------------------------------------------
# Model building
# ---------------------------------------------------------------------
def build_model():
    if MODEL in mdb.models.keys():
        del mdb.models[MODEL]
    m = mdb.Model(name=MODEL)

    # Quarter plate: x from 0 to A, y from 0 to B, quarter hole at the origin
    s = m.ConstrainedSketch(name='outline', sheetSize=4.0 * B)
    s.Line(point1=(R, 0.0), point2=(A, 0.0))
    s.Line(point1=(A, 0.0), point2=(A, B))
    s.Line(point1=(A, B), point2=(0.0, B))
    s.Line(point1=(0.0, B), point2=(0.0, R))
    s.ArcByCenterEnds(center=(0.0, 0.0), point1=(0.0, R), point2=(R, 0.0),
                      direction=CLOCKWISE)
    p = m.Part(name=PART, dimensionality=TWO_D_PLANAR, type=DEFORMABLE_BODY)
    p.BaseShell(sketch=s)

    # Split into 3 four-sided regions for a structured mesh:
    #   horizontal line y = A, and a 45-degree line from the hole to (A, A)
    ps = m.ConstrainedSketch(name='partition', sheetSize=4.0 * B)
    ps.Line(point1=(0.0, A), point2=(A, A))
    ps.Line(point1=(C45, C45), point2=(A, A))
    p.PartitionFaceBySketch(faces=p.faces, sketch=ps)

    # Sets on the geometry (they follow the mesh automatically)
    p.Set(name='ALL', faces=p.faces)
    p.Set(name='PEAK', vertices=p.vertices.findAt(((R, 0.0, 0.0),)))   # max stress point
    p.Set(name='SIDE', vertices=p.vertices.findAt(((0.0, R, 0.0),)))   # compressive point
    p.Set(name='XSYMM', edges=p.edges.getByBoundingBox(
        xMin=-TOL, xMax=TOL, yMin=-TOL, yMax=B + TOL, zMin=-TOL, zMax=TOL))
    p.Set(name='YSYMM', edges=p.edges.getByBoundingBox(
        xMin=-TOL, xMax=A + TOL, yMin=-TOL, yMax=TOL, zMin=-TOL, zMax=TOL))
    p.Surface(name='LOAD', side1Edges=p.edges.getByBoundingBox(
        xMin=-TOL, xMax=A + TOL, yMin=B - TOL, yMax=B + TOL, zMin=-TOL, zMax=TOL))

    # Material and section (linear elastic, plane stress)
    mat = m.Material(name='STEEL')
    mat.Elastic(table=((E_MOD, NU),))
    m.HomogeneousSolidSection(name='PLATE_SEC', material='STEEL', thickness=T)
    p.SectionAssignment(region=p.sets['ALL'], sectionName='PLATE_SEC')

    # Assembly
    a = m.rootAssembly
    a.DatumCsysByDefault(CARTESIAN)
    inst = a.Instance(name=INST, part=p, dependent=ON)

    # Step (linear static)
    m.StaticStep(name='Load', previous='Initial')
    m.fieldOutputRequests['F-Output-1'].setValues(variables=('S', 'E', 'U', 'RF'))

    # Boundary conditions: symmetry lines
    m.DisplacementBC(name='Sym_X0', createStepName='Initial',
                     region=inst.sets['XSYMM'], u1=SET)
    m.DisplacementBC(name='Sym_Y0', createStepName='Initial',
                     region=inst.sets['YSYMM'], u2=SET)

    # Load: tension on the top edge (negative pressure = pulling)
    m.Pressure(name='Tension', createStepName='Load',
               region=inst.surfaces['LOAD'], magnitude=-SIGMA)
    return m, p, a


# ---------------------------------------------------------------------
# Meshing
# ---------------------------------------------------------------------
def edge_at(p, x, y):
    return p.edges.findAt(((x, y, 0.0),))


def element_types():
    table = {'CPS8R': (CPS8R, CPS6M), 'CPS8': (CPS8, CPS6M),
             'CPS4R': (CPS4R, CPS3), 'CPS4': (CPS4, CPS3)}
    quad, tri = table[ELEM_TYPE]
    return (mesh.ElemType(elemCode=quad, elemLibrary=STANDARD),
            mesh.ElemType(elemCode=tri, elemLibrary=STANDARD))


# Radial edges: points on them (used to find them again after each remesh)
RADIAL_POINTS = [((R + A) / 2.0, 0.0),                        # bottom edge
                 ((C45 + A) / 2.0, (C45 + A) / 2.0),          # 45-degree line
                 (0.0, (R + A) / 2.0)]                         # left edge


def seed_radial(p, pt, number, small_at_start):
    e = edge_at(p, pt[0], pt[1])
    if small_at_start:
        p.seedEdgeByBias(biasMethod=SINGLE, end1Edges=e, ratio=BIAS_RATIO,
                         number=number, constraint=FIXED)
    else:
        p.seedEdgeByBias(biasMethod=SINGLE, end2Edges=e, ratio=BIAS_RATIO,
                         number=number, constraint=FIXED)


def bias_is_wrong(p, pt):
    """True if the small elements ended up far from the hole."""
    nodes = edge_at(p, pt[0], pt[1])[0].getNodes()
    dist = sorted([math.sqrt(n.coordinates[0] ** 2 + n.coordinates[1] ** 2)
                   for n in nodes])
    if len(dist) < 3:
        return False
    return (dist[1] - dist[0]) > (dist[-1] - dist[-2])


def mesh_part(p, n45):
    n_rad = RADIAL_FACTOR * n45
    n_up = max(2, int(math.ceil((B - A) / (A / float(n45)))))

    p.deleteMesh()
    p.deleteSeeds()
    p.setMeshControls(regions=p.faces, elemShape=QUAD, technique=STRUCTURED)
    p.setElementType(regions=(p.faces,), elemTypes=element_types())

    # Edges along the hole direction: n45 elements each (opposite edges match)
    tangential = [(R * math.cos(math.radians(22.5)), R * math.sin(math.radians(22.5))),
                  (R * math.cos(math.radians(67.5)), R * math.sin(math.radians(67.5))),
                  (A, A / 2.0),       # right edge, lower part
                  (A / 2.0, A),       # horizontal split line
                  (A / 2.0, B)]       # top (loaded) edge
    for pt in tangential:
        p.seedEdgeByNumber(edges=edge_at(p, pt[0], pt[1]), number=n45, constraint=FIXED)

    # Upper rectangle, vertical edges
    for pt in [(0.0, (A + B) / 2.0), (A, (A + B) / 2.0)]:
        p.seedEdgeByNumber(edges=edge_at(p, pt[0], pt[1]), number=n_up, constraint=FIXED)

    # Radial edges with bias (small elements at the hole).
    # The direction of an edge is not known in advance, so mesh once,
    # check each edge, and flip the bias where needed.
    flags = [True, True, True]
    for pt, f in zip(RADIAL_POINTS, flags):
        seed_radial(p, pt, n_rad, f)
    p.generateMesh()
    wrong = [bias_is_wrong(p, pt) for pt in RADIAL_POINTS]
    if any(wrong):
        p.deleteMesh()
        for i, pt in enumerate(RADIAL_POINTS):
            if wrong[i]:
                flags[i] = not flags[i]
                seed_radial(p, pt, n_rad, flags[i])
        p.generateMesh()
        if any([bias_is_wrong(p, pt) for pt in RADIAL_POINTS]):
            log('  WARNING: radial bias could not be set toward the hole - check the picture.')

    if len(p.elements) == 0:
        raise RuntimeError('Mesh generation failed for n45 = %d' % n45)
    return n_rad, n_up


# ---------------------------------------------------------------------
# Job and results
# ---------------------------------------------------------------------
def job_completed(jobname):
    sta = jobname + '.sta'
    if not os.path.exists(sta):
        return False
    with open(sta, 'r') as f:
        return 'COMPLETED SUCCESSFULLY' in f.read().upper()


def max_component(field, comp):
    """Largest value of one stress component over the whole field."""
    best = -1.0e30
    try:
        for blk in field.bulkDataBlocks:
            best = max(best, float(blk.data[:, comp].max()))
    except Exception:
        for v in field.values:
            best = max(best, float(v.data[comp]))
    return best


def save_picture(odb, jobname):
    try:
        vp = session.viewports[session.currentViewportName]
        vp.setValues(displayedObject=odb)
        vp.odbDisplay.display.setValues(plotState=(CONTOURS_ON_UNDEF,))
        vp.odbDisplay.setPrimaryVariable(variableLabel='S', outputPosition=INTEGRATION_POINT,
                                         refinement=(COMPONENT, 'S22'))
        try:
            vp.odbDisplay.commonOptions.setValues(visibleEdges=ALL)   # show the mesh lines
        except Exception:
            pass
        vp.view.fitView()
        session.printToFile(fileName=jobname + '_S22', format=PNG, canvasObjects=(vp,))
    except Exception as exc:
        log('  (picture not saved: %s)' % exc)


def extract(jobname):
    odb = session.openOdb(name=jobname + '.odb', readOnly=True)
    try:
        inst = odb.rootAssembly.instances[INST]
        frame = odb.steps['Load'].frames[-1]
        S = frame.fieldOutputs['S']

        # Peak point (R, 0): hoop stress = S22 (index 1)
        vals = [v.data[1] for v in
                S.getSubset(region=inst.nodeSets['PEAK'], position=ELEMENT_NODAL).values]
        s22_peak_avg = sum(vals) / len(vals)
        s22_peak_max = max(vals)

        # Side point (0, R): hoop stress = S11 (index 0), about -SIGMA expected
        vals = [v.data[0] for v in
                S.getSubset(region=inst.nodeSets['SIDE'], position=ELEMENT_NODAL).values]
        s11_side = sum(vals) / len(vals)

        s22_max_ip = max_component(S, 1)   # at integration points (no extrapolation)

        # Equilibrium: reactions on the y = 0 symmetry line
        rf = frame.fieldOutputs['RF'].getSubset(region=inst.nodeSets['YSYMM'])
        rf_sum = sum([v.data[1] for v in rf.values])

        n_el = len(inst.elements)
        n_nd = len(inst.nodes)
        if SAVE_PICTURES:
            save_picture(odb, jobname)
    finally:
        odb.close()
    return dict(s22_peak_avg=s22_peak_avg, s22_peak_max=s22_peak_max,
                s11_side=s11_side, s22_max_ip=s22_max_ip, rf_sum=rf_sum,
                n_el=n_el, n_nd=n_nd)


# ---------------------------------------------------------------------
# Output files
# ---------------------------------------------------------------------
COLUMNS = ['run', 'job', 'elem_type', 'n_elem_on_quarter_hole', 'n_radial',
           'h_at_hole_mm', 'n_elements', 'n_nodes', 'dof',
           'S22_peak_avg_MPa', 'S22_peak_max_unavg_MPa', 'S22_max_intpt_MPa',
           'Kt_gross_FE', 'Kt_net_FE', 'Kt_net_Peterson', 'Kt_net_Heywood',
           'err_vs_Peterson_pct', 'change_vs_prev_pct',
           'S11_side_over_sigma', 'RF_sum_N', 'RF_expected_N', 'RF_error_pct',
           'wall_time_s', 'status']


def write_csv(rows):
    with open('mesh_study_results.csv', 'w') as f:
        f.write(','.join(COLUMNS) + '\n')
        for r in rows:
            f.write(','.join([str(r.get(c, '')) for c in COLUMNS]) + '\n')


def fmt(x, n=4):
    return ('%.' + str(n) + 'f') % x


# ---------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------
def main():
    if D / W > 0.5 or L < 2.0 * W:
        raise ValueError('Use D/W <= 0.5 and L >= 2*W (better L >= 3*W).')

    if not os.path.exists(WORK_DIR):
        os.makedirs(WORK_DIR)
    os.chdir(WORK_DIR)
    if os.path.exists('study_log.txt'):
        os.remove('study_log.txt')

    dw = D / W
    sigma_net = SIGMA * W / (W - D)
    kt_pet = kt_net_peterson(dw)
    kt_hey = kt_net_heywood(dw)
    rf_expected = -SIGMA * A * T

    log('Plate with hole - mesh study')
    log('W = %g mm, L = %g mm, D = %g mm, t = %g mm, sigma = %g MPa, D/W = %.3f'
        % (W, L, D, T, SIGMA, dw))
    log('Net-section stress = %.3f MPa' % sigma_net)
    log('Textbook Kt_net: Peterson = %.4f, Heywood = %.4f (infinite plate: 3.000)'
        % (kt_pet, kt_hey))
    log('Element type: %s' % ELEM_TYPE)

    m, p, a = build_model()

    rows = []
    prev_kt = None
    for i, n45 in enumerate(N45_LIST):
        jobname = 'PlateHole_%s_m%02d' % (ELEM_TYPE, i + 1)
        row = {'run': i + 1, 'job': jobname, 'elem_type': ELEM_TYPE,
               'n_elem_on_quarter_hole': 2 * n45,
               'h_at_hole_mm': fmt(R * (math.pi / 4.0) / n45, 4),
               'Kt_net_Peterson': fmt(kt_pet), 'Kt_net_Heywood': fmt(kt_hey),
               'RF_expected_N': fmt(rf_expected, 3)}
        try:
            n_rad, n_up = mesh_part(p, n45)
            a.regenerate()
            row['n_radial'] = n_rad

            if jobname in mdb.jobs.keys():
                del mdb.jobs[jobname]
            j = mdb.Job(name=jobname, model=MODEL, numCpus=NUM_CPUS,
                        description='Plate with hole, mesh level %d' % (i + 1))
            t0 = time.time()
            j.submit(consistencyChecking=OFF)
            j.waitForCompletion()
            row['wall_time_s'] = fmt(time.time() - t0, 1)

            if not job_completed(jobname):
                row['status'] = 'FAILED (see .msg/.dat)'
                log('Run %d: job did not complete' % (i + 1))
                rows.append(row)
                write_csv(rows)
                continue

            res = extract(jobname)
            kt_net = res['s22_peak_avg'] / sigma_net
            row.update({
                'n_elements': res['n_el'], 'n_nodes': res['n_nd'], 'dof': 2 * res['n_nd'],
                'S22_peak_avg_MPa': fmt(res['s22_peak_avg'], 3),
                'S22_peak_max_unavg_MPa': fmt(res['s22_peak_max'], 3),
                'S22_max_intpt_MPa': fmt(res['s22_max_ip'], 3),
                'Kt_gross_FE': fmt(res['s22_peak_avg'] / SIGMA),
                'Kt_net_FE': fmt(kt_net),
                'err_vs_Peterson_pct': fmt(100.0 * (kt_net - kt_pet) / kt_pet, 3),
                'change_vs_prev_pct': ('' if prev_kt is None else
                                       fmt(100.0 * (kt_net - prev_kt) / kt_net, 3)),
                'S11_side_over_sigma': fmt(res['s11_side'] / SIGMA),
                'RF_sum_N': fmt(res['rf_sum'], 3),
                'RF_error_pct': fmt(100.0 * (res['rf_sum'] - rf_expected) / abs(rf_expected), 4),
                'status': 'OK'})
            prev_kt = kt_net
            log('Run %d: %d elements on quarter hole, %d elements, Kt_net = %.4f '
                '(Peterson %.4f, error %s %%)'
                % (i + 1, 2 * n45, res['n_el'], kt_net, kt_pet, row['err_vs_Peterson_pct']))
        except Exception as exc:
            row['status'] = 'ERROR: %s' % str(exc).replace(',', ';')
            log('Run %d: ERROR %s' % (i + 1, exc))
        rows.append(row)
        write_csv(rows)    # write after every run, so nothing is lost

    # Convergence: first (coarsest) mesh whose Kt is within the tolerance of the finest mesh
    conv = None
    ok_rows = [r for r in rows if r.get('status') == 'OK']
    if len(ok_rows) > 1:
        kt_fine = float(ok_rows[-1]['Kt_net_FE'])
        for r in ok_rows[:-1]:
            if abs(float(r['Kt_net_FE']) - kt_fine) / kt_fine * 100.0 < CONV_TOL_PCT:
                conv = r
                break

    with open('summary.txt', 'w') as f:
        f.write('Plate with a central hole - mesh study summary\n')
        f.write('W = %g mm, L = %g mm, D = %g mm, t = %g mm, sigma = %g MPa\n'
                % (W, L, D, T, SIGMA))
        f.write('E = %g MPa, nu = %g, element type %s, plane stress, quarter model\n'
                % (E_MOD, NU, ELEM_TYPE))
        f.write('D/W = %.3f, net-section stress = %.3f MPa\n' % (dw, sigma_net))
        f.write('Kt_net textbook: Peterson %.4f, Heywood %.4f\n' % (kt_pet, kt_hey))
        if ok_rows:
            last = ok_rows[-1]
            f.write('Finest mesh: Kt_net = %s (error vs Peterson %s %%), '
                    'equilibrium error %s %%\n'
                    % (last['Kt_net_FE'], last['err_vs_Peterson_pct'], last['RF_error_pct']))
        if conv:
            f.write('Converged (within %.1f %% of finest mesh) from run %d: %d elements on quarter hole, '
                    '%s elements, Kt_net = %s\n'
                    % (CONV_TOL_PCT, conv['run'], conv['n_elem_on_quarter_hole'],
                       conv['n_elements'], conv['Kt_net_FE']))
        else:
            f.write('No convergence within %.1f %% - add finer meshes to N45_LIST.\n'
                    % CONV_TOL_PCT)
    log(open('summary.txt').read())

    mdb.saveAs(pathName='PlateHole_model.cae')
    log('Done. Results in folder: %s' % os.getcwd())


main()
