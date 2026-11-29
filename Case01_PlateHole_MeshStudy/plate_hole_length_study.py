# -*- coding: utf-8 -*-
"""
LENGTH STUDY ONLY (copy of plate_hole_param_studies.py with Study A on, Study B and mesh check off), Abaqus 2024 re-run.
AI-assisted FEA - Case study #1, part 2
Plate with a central hole: two parameter studies with a converged mesh.

STUDY A - plate length:  does the 0.4-0.5 % gap to the textbook come from the
          plate being short?  Same hole (d/W = 0.2), plate length L/W = 2, 3, 4, 6, 9.
STUDY B - hole size:     d/W = 0.05 ... 0.50 on a long plate (L/W = 9), FE versus
          the Peterson and Heywood formulas.

The mesh is the converged mesh from the mesh study (N45 elements on each 45-degree
part of the hole edge). The radial element count grows with the plate size so the
elements at the hole stay about as long as they are wide.

HOW TO RUN (inside the case folder):  double-click run_case01_part2.bat
   or:  abaqus cae noGUI=plate_hole_param_studies.py
Results: results_studies/length_study.csv, results_studies/dw_study.csv,
         results_studies/summary_studies.txt, one picture per run.
Works with Python 2 and Python 3 Abaqus versions.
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
# USER SETTINGS
# =====================================================================
W = 100.0          # plate width (mm), kept fixed
T = 1.0            # thickness (mm)
SIGMA = 100.0      # remote tensile stress (MPa)
E_MOD = 210000.0   # Young's modulus (MPa)
NU = 0.3

ELEM_TYPE = 'CPS8R'
N45 = 8            # 16 elements on the quarter hole: within 0.02 % of the finest mesh
BIAS_RATIO = 8.0   # radial elements: largest / smallest size
RADIAL_SIZE_FACTOR = 0.75   # first radial element at the hole <= 0.75 x element length along the hole
                            # (same proportions as the converged mesh of the mesh study)

RUN_STUDY_A = True          # plate length study (2024 re-run)
RUN_STUDY_B = False         # hole size study is in plate_hole_param_studies_v3.py
MESH_CHECK = []                                   # not needed for the length study

LENGTH_STUDY_DW = 0.2
LENGTH_STUDY_LW = [2.0, 3.0, 4.0, 6.0, 9.0]          # L / W

DW_STUDY_LW = 9.0                                    # long plate
DW_STUDY_DW = [0.05, 0.10, 0.15, 0.20, 0.25, 0.30, 0.35, 0.40, 0.45, 0.50]

NUM_CPUS = 1
WORK_DIR = 'results_length'
SAVE_PICTURES = True
# =====================================================================

MODEL = 'PlateHole'
PART = 'PLATE'
INST = 'PLATE-1'

# Geometry globals, set by set_geometry() before each run
L = D = R = A = B = C45 = TOL = None


def set_geometry(length, diameter):
    global L, D, R, A, B, C45, TOL
    L = float(length)
    D = float(diameter)
    R = D / 2.0
    A = W / 2.0
    B = L / 2.0
    C45 = R / math.sqrt(2.0)
    TOL = 1.0e-3 * R


def radial_count(n45):
    """Radial elements: at least 2*n45, and enough that the first element at the
    hole is not much longer than an element along the hole edge."""
    h_arc = R * (math.pi / 4.0) / n45
    length = A - R                      # shortest radial edge
    n = 2 * n45
    while n < 400:
        q = BIAS_RATIO ** (1.0 / (n - 1))
        smallest = length * (q - 1.0) / (q ** n - 1.0)
        if smallest <= RADIAL_SIZE_FACTOR * h_arc:
            break
        n += 1
    return n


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
def radial_points():
    return [((R + A) / 2.0, 0.0),                        # bottom edge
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
    n_rad = radial_count(n45)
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
    for pt, f in zip(radial_points(), flags):
        seed_radial(p, pt, n_rad, f)
    p.generateMesh()
    wrong = [bias_is_wrong(p, pt) for pt in radial_points()]
    if any(wrong):
        p.deleteMesh()
        for i, pt in enumerate(radial_points()):
            if wrong[i]:
                flags[i] = not flags[i]
                seed_radial(p, pt, n_rad, flags[i])
        p.generateMesh()
        if any([bias_is_wrong(p, pt) for pt in radial_points()]):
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
# One run
# ---------------------------------------------------------------------
def run_one(tag, length, diameter, n45=None):
    n45 = N45 if n45 is None else n45
    set_geometry(length, diameter)
    dw = D / W
    sigma_net = SIGMA * W / (W - D)
    row = {'job': tag, 'n_elem_on_quarter_hole': 2 * (N45 if n45 is None else n45), 'L_over_W': fmt(L / W, 2), 'd_over_W': fmt(dw, 3),
           'Kt_net_Peterson': fmt(kt_net_peterson(dw)), 'Kt_net_Heywood': fmt(kt_net_heywood(dw))}
    try:
        m, p, a = build_model()
        n_rad, n_up = mesh_part(p, n45)
        a.regenerate()
        row['n_radial'] = n_rad
        if tag in mdb.jobs.keys():
            del mdb.jobs[tag]
        j = mdb.Job(name=tag, model=MODEL, numCpus=NUM_CPUS)
        t0 = time.time()
        j.submit(consistencyChecking=OFF)
        j.waitForCompletion()
        row['wall_time_s'] = fmt(time.time() - t0, 1)
        if not job_completed(tag):
            row['status'] = 'FAILED (see .msg/.dat)'
            return row
        res = extract(tag)
        kt_net = res['s22_peak_avg'] / sigma_net
        kt_p = kt_net_peterson(dw)
        kt_h = kt_net_heywood(dw)
        rf_expected = -SIGMA * A * T
        row.update({
            'n_elements': res['n_el'],
            'S22_peak_MPa': fmt(res['s22_peak_avg'], 3),
            'Kt_gross_FE': fmt(res['s22_peak_avg'] / SIGMA),
            'Kt_net_FE': fmt(kt_net),
            'err_vs_Peterson_pct': fmt(100.0 * (kt_net - kt_p) / kt_p, 3),
            'err_vs_Heywood_pct': fmt(100.0 * (kt_net - kt_h) / kt_h, 3),
            'S11_side_over_sigma': fmt(res['s11_side'] / SIGMA),
            'RF_error_pct': fmt(100.0 * (res['rf_sum'] - rf_expected) / abs(rf_expected), 4),
            'status': 'OK'})
        log('%s: L/W = %.1f, d/W = %.3f, Kt_net = %.4f (Peterson %.4f, %s %%; Heywood %.4f, %s %%)'
            % (tag, L / W, dw, kt_net, kt_p, row['err_vs_Peterson_pct'], kt_h, row['err_vs_Heywood_pct']))
    except Exception as exc:
        row['status'] = 'ERROR: %s' % str(exc).replace(',', ';')
        log('%s: ERROR %s' % (tag, exc))
    return row


COLUMNS = ['job', 'n_elem_on_quarter_hole', 'L_over_W', 'd_over_W', 'n_radial', 'n_elements', 'S22_peak_MPa',
           'Kt_gross_FE', 'Kt_net_FE', 'Kt_net_Peterson', 'Kt_net_Heywood',
           'err_vs_Peterson_pct', 'err_vs_Heywood_pct', 'S11_side_over_sigma',
           'RF_error_pct', 'wall_time_s', 'status']


def write_csv(name, rows):
    with open(name, 'w') as f:
        f.write(','.join(COLUMNS) + '\n')
        for r in rows:
            f.write(','.join([str(r.get(c, '')) for c in COLUMNS]) + '\n')


def fmt(x, n=4):
    return ('%.' + str(n) + 'f') % x


def main():
    if not os.path.exists(WORK_DIR):
        os.makedirs(WORK_DIR)
    os.chdir(WORK_DIR)
    if os.path.exists('study_log.txt'):
        os.remove('study_log.txt')
    log('Case 01 part 2 - parameter studies, %s, %d elements on the quarter hole'
        % (ELEM_TYPE, 2 * N45))

    rows_a = []
    if RUN_STUDY_A:
        log('--- Study A: plate length (d/W = %.2f) ---' % LENGTH_STUDY_DW)
    for i, lw in enumerate(LENGTH_STUDY_LW if RUN_STUDY_A else []):
        tag = 'PH_len_%02d_LW%s' % (i + 1, ('%.0f' % lw))
        rows_a.append(run_one(tag, lw * W, LENGTH_STUDY_DW * W))
        write_csv('length_study.csv', rows_a)

    rows_b = []
    if RUN_STUDY_B:
        log('--- Study B: hole size (L/W = %.1f) ---' % DW_STUDY_LW)
        for i, dw in enumerate(DW_STUDY_DW):
            tag = 'PH2_dw_%02d_d%03d' % (i + 1, int(round(dw * 100)))
            rows_b.append(run_one(tag, DW_STUDY_LW * W, dw * W))
            write_csv('dw_study_v2.csv', rows_b)
    rows_c = []
    if MESH_CHECK:
        log('--- Mesh check: same hole sizes with a finer mesh ---')
        for i, (dw, n45) in enumerate(MESH_CHECK):
            tag = 'PH2_chk_%02d_d%03d_n%d' % (i + 1, int(round(dw * 100)), 2 * n45)
            rows_c.append(run_one(tag, DW_STUDY_LW * W, dw * W, n45))
            write_csv('dw_mesh_check.csv', rows_c)

    with open('summary_length_study.txt', 'w') as f:
        f.write('Study A - plate length, d/W = %.2f\n' % LENGTH_STUDY_DW)
        for r in rows_a:
            f.write('  L/W = %s: Kt_net = %s, vs Peterson %s %%, vs Heywood %s %% [%s]\n'
                    % (r['L_over_W'], r.get('Kt_net_FE', '-'), r.get('err_vs_Peterson_pct', '-'),
                       r.get('err_vs_Heywood_pct', '-'), r.get('status', '')))
        f.write('Study B - hole size, L/W = %.1f\n' % DW_STUDY_LW)
        for r in rows_b:
            f.write('  d/W = %s: Kt_net = %s, vs Peterson %s %%, vs Heywood %s %% [%s]\n'
                    % (r['d_over_W'], r.get('Kt_net_FE', '-'), r.get('err_vs_Peterson_pct', '-'),
                       r.get('err_vs_Heywood_pct', '-'), r.get('status', '')))
        f.write('Mesh check (finer mesh)\n')
        for r in rows_c:
            f.write('  d/W = %s, %s elements on quarter hole: Kt_net = %s, vs Peterson %s %% [%s]\n'
                    % (r['d_over_W'], r['n_elem_on_quarter_hole'], r.get('Kt_net_FE', '-'),
                       r.get('err_vs_Peterson_pct', '-'), r.get('status', '')))
    log(open('summary_length_study.txt').read())
    log('Done. Results in folder: %s' % os.getcwd())


main()
