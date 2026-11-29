# -*- coding: utf-8 -*-
"""
Flagship 1 - Step 1 (A1 + A2): 8-MW wind turbine tower shell buckling benchmark
Linear analysis (LA) and linear buckling analysis (LBA) in Abaqus.

Benchmark (open access, CC BY 4.0):
  A.J. Sadowski, M. Seidel (2023). 8-MW wind turbine tower computational shell buckling
  benchmark. Part 2: Detailed reference solution. Engineering Failure Analysis 148, 107133.

WHAT THE SCRIPT DOES
  1. Builds the upper 36 m segment of the tower: 14 conical / cylindrical steel strakes
     (shell of revolution, S4R elements) + the top flange as one B31 pipe beam.
     Base: bottom edge tied (kinematic coupling) to a fully fixed centre point.
     Top:  flange beam tied (kinematic coupling) to the top edge of Strake 102.
  2. For each mesh level and each load case (LC1, LC2):
       LA  - linear static analysis -> base reactions and tip displacements (paper Table 3)
       LBA - linear buckling (Lanczos, 10 modes, only positive eigenvalues) -> load factors
             and the height of the largest radial buckle (paper Table 4)
     All loads, including self-weight, are scaled together (as in the paper).
  3. Writes results/la_results.csv, results/lba_results.csv, results/summary.txt and
     pictures of the first buckling mode.

HOW TO RUN: double-click run_step1_LA_LBA.bat
            (or: abaqus cae noGUI=tower_benchmark_LA_LBA.py)
UNITS: mm, N, MPa, tonne, s.   Axis 2 (y) = vertical tower axis, as in the paper.
Works with Python 2 and Python 3 versions of Abaqus.
"""
from __future__ import print_function

import os
import re
import math
import time

from abaqus import mdb, session
from abaqusConstants import *
from caeModules import *
from driverUtils import executeOnCaeStartup
executeOnCaeStartup()
import mesh

# =====================================================================
# USER SETTINGS
# =====================================================================
# Mesh levels: 1.0 = the paper's mesh (266,513 S4R elements, N = 247 around).
# 0.5 = half the elements in each direction (about 4x fewer, quick first check).
MESH_FACTORS = [0.5, 1.0]
LOAD_CASES = ['LC1', 'LC2']
RUN_LA = True
RUN_LBA = True
NUM_EIGEN = 10
NUM_CPUS = 2
WORK_DIR = 'results_2024'      # Abaqus 2024 re-run (2025 results stay in 'results')
SAVE_PICTURES = True
REUSE_FINISHED_JOBS = True     # do not re-run jobs that already completed
# =====================================================================

# ---- Geometry: Table 1 of the paper (top to bottom) -----------------
# (name, h, r_top, r_bottom, t)  [mm]
STRAKES = [
    ('S102', 2319, 2072.50, 2128.95, 13),
    ('S103', 2569, 2128.95, 2196.70, 13),
    ('S104', 2684, 2196.70, 2267.55, 14),
    ('S105', 2675, 2267.55, 2338.10, 14),
    ('S106', 2416, 2338.10, 2401.85, 14),
    ('S107', 2657, 2401.85, 2471.95, 14),
    ('S108', 2648, 2471.95, 2541.85, 15),
    ('S109', 2639, 2541.85, 2611.45, 15),
    ('S110', 2630, 2611.45, 2680.85, 15),
    ('S111', 2621, 2680.85, 2750.00, 15),
    ('S112', 2068, 2750.00, 2750.00, 15),
    ('S113', 2067, 2750.00, 2750.00, 16),
    ('S114', 2368, 2750.00, 2750.00, 16),
    ('S115', 2897, 2750.00, 2750.00, 17),
]
# Meridional mesh M per strake and circumferential N (Table 2 of the paper)
M_PAPER = {'S102': 82, 'S103': 89, 'S104': 88, 'S105': 87, 'S106': 77, 'S107': 84,
           'S108': 80, 'S109': 78, 'S110': 77, 'S111': 76, 'S112': 59, 'S113': 58,
           'S114': 66, 'S115': 78}
N_PAPER = 247
FLANGE_H = 600.0         # Flange 101 (beam)
FLANGE_R = 2072.50       # mid-surface radius
FLANGE_T = 50.0

# ---- Material -------------------------------------------------------
E_MOD = 210000.0         # MPa
NU = 0.3
RHO = 7.85e-9            # tonne/mm^3 (7850 kg/m^3)
GRAV = 9810.0            # mm/s^2

# ---- Loads at the top node of Flange 101 ----------------------------
# Q along +x; M about z in the same sense as the moment of Q; V downward; T about y.
LOADS = {
    'LC1': {'Q': 1.76e6, 'M': 33.0e9, 'V': 4.0e6, 'T': 0.0},
    'LC2': {'Q': 1.60e6, 'M': 30.0e9, 'V': 4.0e6, 'T': 22.0e9},
}

# ---- Published reference values (paper Tables 3 and 4) --------------
REF_LA = {
    'LC1': {'RF1': -1.76e6, 'RF2': 4.66e6, 'RM2': -6.90e-1, 'RM3': 9.61e10,
            'U1': 267.0, 'U2': -3.20, 'UR2': 0.0, 'UR3': -1.48e-2},
    'LC2': {'RF1': -1.60e6, 'RF2': 4.66e6, 'RM2': -2.20e10, 'RM3': 8.74e10,
            'U1': 242.0, 'U2': -3.20, 'UR2': 7.24e-3, 'UR3': -1.35e-2},
}
REF_LBA = {
    'LC1': [2.901, 2.907, 2.963, 2.967, 2.980, 2.984, 3.020, 3.021, 3.028, 3.033],
    'LC2': [1.401, 1.401, 1.559, 1.559, 1.673, 1.673, 1.768, 1.768, 1.854, 1.854],
}
REF_LBA_MODE1_Y = {'LC1': 8138.2, 'LC2': 23818.7}     # height of the largest radial buckle
REF_MASS_T = 67.4136

# ---- Derived geometry (y = 0 at the bottom of Strake 115) -----------
H_SHELL = float(sum([s[1] for s in STRAKES]))          # 35,258 mm
Y_TOP_SHELL = H_SHELL
Y_TIP = H_SHELL + FLANGE_H                              # load point, 35,858 mm
STRAKE_Y = {}                                           # name -> (y_bottom, y_top)
_y = H_SHELL
for (nm, h, rt, rb, t) in STRAKES:
    STRAKE_Y[nm] = (_y - h, _y)
    _y -= h


def strake_at(y):
    for nm in STRAKE_Y:
        yb, yt = STRAKE_Y[nm]
        if yb - 1e-6 <= y <= yt + 1e-6:
            return nm
    return '?'


def log(msg):
    print(msg)
    with open('run_log.txt', 'a') as f:
        f.write(msg + '\n')


def fmt(x, n=4):
    return ('%.' + str(n) + 'g') % x


def pct(a, b):
    if b == 0:
        return ''
    return '%.3f' % (100.0 * (a - b) / abs(b))


# =====================================================================
# Model
# =====================================================================
def build_model(name, mesh_factor):
    if name in mdb.models.keys():
        del mdb.models[name]
    m = mdb.Model(name=name)

    # --- Shell of revolution (meridian in the x-y plane, revolved about y) ---
    s = m.ConstrainedSketch(name='meridian', sheetSize=100000.0)
    s.ConstructionLine(point1=(0.0, -1000.0), point2=(0.0, 1000.0))
    pts = [(STRAKES[-1][3], 0.0)]                       # bottom of Strake 115
    y = 0.0
    for (nm, h, rt, rb, t) in reversed(STRAKES):
        y += h
        pts.append((rt, y))
    for i in range(len(pts) - 1):
        s.Line(point1=pts[i], point2=pts[i + 1])
    p = m.Part(name='TOWER', dimensionality=THREE_D, type=DEFORMABLE_BODY)
    p.BaseShellRevolve(sketch=s, angle=360.0, flipRevolveDirection=OFF)

    # Strakes with the same radius (112-115) are merged into one face by the revolve.
    # Cut the shell at every strake junction that has no circular edge yet.
    big = 4000.0
    for (nm, h, rt, rb, t) in STRAKES[:-1]:
        yj = STRAKE_Y[nm][0]                             # junction below this strake
        if len(p.edges.getByBoundingBox(xMin=-big, xMax=big, yMin=yj - 0.5, yMax=yj + 0.5,
                                        zMin=-big, zMax=big)) > 0:
            continue
        dp = p.DatumPlaneByPrincipalPlane(principalPlane=XZPLANE, offset=yj)
        p.PartitionFaceByDatumPlane(datumPlane=p.datums[dp.id], faces=p.faces)

    # --- Material and sections ---
    mat = m.Material(name='STEEL')
    mat.Elastic(table=((E_MOD, NU),))
    mat.Density(table=((RHO,),))
    r_max = 3000.0
    for (nm, h, rt, rb, t) in STRAKES:
        sec = 'SHELL_t%d' % t
        if sec not in m.sections.keys():
            m.HomogeneousShellSection(name=sec, preIntegrate=OFF, material='STEEL',
                                      thicknessType=UNIFORM, thickness=float(t),
                                      idealization=NO_IDEALIZATION, poissonDefinition=DEFAULT,
                                      integrationRule=SIMPSON, numIntPts=5)
        yb, yt = STRAKE_Y[nm]
        faces = p.faces.getByBoundingBox(xMin=-r_max, xMax=r_max, yMin=yb - 1.0, yMax=yt + 1.0,
                                         zMin=-r_max, zMax=r_max)
        if len(faces) != 1:
            raise RuntimeError('Expected one face for %s, found %d' % (nm, len(faces)))
        p.Set(name=nm, faces=faces)
        p.SectionAssignment(region=p.sets[nm], sectionName=sec, offsetType=MIDDLE_SURFACE)

    # --- Mesh: N around, M along each strake (scaled by mesh_factor) ---
    n_circ = int(math.ceil(N_PAPER * mesh_factor))
    techniques = {}
    for (nm, h, rt, rb, t) in STRAKES:
        reg = p.sets[nm].faces
        used = None
        for tech in (STRUCTURED, SWEEP, FREE):
            try:
                if tech == FREE:
                    p.setMeshControls(regions=reg, elemShape=QUAD, technique=FREE, algorithm=MEDIAL_AXIS)
                else:
                    p.setMeshControls(regions=reg, elemShape=QUAD, technique=tech)
                used = str(tech)
                break
            except Exception:
                continue
        techniques[nm] = used
    log('    mesh technique per strake: ' + ', '.join(['%s %s' % (k, techniques[k]) for k, _, _, _, _ in STRAKES]))
    p.setElementType(regions=(p.faces,), elemTypes=(
        mesh.ElemType(elemCode=S4R, elemLibrary=STANDARD, secondOrderAccuracy=OFF,
                      hourglassControl=DEFAULT),
        mesh.ElemType(elemCode=S3R, elemLibrary=STANDARD)))
    for (nm, h, rt, rb, t) in STRAKES:
        n_mer = int(math.ceil(M_PAPER[nm] * mesh_factor))
        face = p.sets[nm].faces[0]
        for eid in face.getEdges():
            e = p.edges[eid]
            if len(e.getVertices()) == 1:                 # full circle
                p.seedEdgeByNumber(edges=(e,), number=n_circ, constraint=FIXED)
            else:                                        # seam line (meridian)
                p.seedEdgeByNumber(edges=(e,), number=n_mer, constraint=FIXED)
    p.generateMesh()
    n_shell = len(p.elements)
    n_expected = n_circ * sum([int(math.ceil(M_PAPER[k] * mesh_factor)) for k, _, _, _, _ in STRAKES])
    log('    shell elements: %d (structured target %d)' % (n_shell, n_expected))
    if n_shell == 0:
        raise RuntimeError('Mesh generation failed')

    # --- Flange 101 as one pipe beam element ---
    pf = m.Part(name='FLANGE', dimensionality=THREE_D, type=DEFORMABLE_BODY)
    pf.WirePolyLine(points=((0.0, 0.0, 0.0), (0.0, FLANGE_H, 0.0)), mergeType=IMPRINT, meshable=ON)
    m.PipeProfile(name='FLANGE_PIPE', r=FLANGE_R + FLANGE_T / 2.0, t=FLANGE_T)
    m.BeamSection(name='FLANGE_SEC', integration=DURING_ANALYSIS, poissonRatio=NU,
                  profile='FLANGE_PIPE', material='STEEL', temperatureVar=LINEAR)
    pf.Set(name='ALL', edges=pf.edges)
    pf.SectionAssignment(region=pf.sets['ALL'], sectionName='FLANGE_SEC')
    pf.assignBeamSectionOrientation(region=pf.sets['ALL'], method=N1_COSINES, n1=(0.0, 0.0, -1.0))
    pf.seedEdgeByNumber(edges=pf.edges, number=1, constraint=FIXED)
    pf.setElementType(regions=(pf.edges,), elemTypes=(mesh.ElemType(elemCode=B31, elemLibrary=STANDARD),))
    pf.generateMesh()

    # --- Assembly ---
    a = m.rootAssembly
    a.DatumCsysByDefault(CARTESIAN)
    it = a.Instance(name='TOWER-1', part=p, dependent=ON)
    fl = a.Instance(name='FLANGE-1', part=pf, dependent=ON)
    a.translate(instanceList=('FLANGE-1',), vector=(0.0, Y_TOP_SHELL, 0.0))

    big = 4000.0
    top_edges = it.edges.getByBoundingBox(xMin=-big, xMax=big, yMin=Y_TOP_SHELL - 1.0,
                                          yMax=Y_TOP_SHELL + 1.0, zMin=-big, zMax=big)
    bot_edges = it.edges.getByBoundingBox(xMin=-big, xMax=big, yMin=-1.0, yMax=1.0,
                                          zMin=-big, zMax=big)
    a.Surface(name='SHELL_TOP', side1Edges=top_edges)
    a.Surface(name='SHELL_BOT', side1Edges=bot_edges)
    a.Set(name='FLANGE_BOT', vertices=fl.vertices.findAt(((0.0, Y_TOP_SHELL, 0.0),)))
    a.Set(name='TIP', vertices=fl.vertices.findAt(((0.0, Y_TIP, 0.0),)))
    rp = a.ReferencePoint(point=(0.0, 0.0, 0.0))
    a.Set(name='RP_BASE', referencePoints=(a.referencePoints[rp.id],))

    m.Coupling(name='TOP_COUPLING', controlPoint=a.sets['FLANGE_BOT'], surface=a.surfaces['SHELL_TOP'],
               influenceRadius=WHOLE_SURFACE, couplingType=KINEMATIC,
               u1=ON, u2=ON, u3=ON, ur1=ON, ur2=ON, ur3=ON)
    m.Coupling(name='BASE_COUPLING', controlPoint=a.sets['RP_BASE'], surface=a.surfaces['SHELL_BOT'],
               influenceRadius=WHOLE_SURFACE, couplingType=KINEMATIC,
               u1=ON, u2=ON, u3=ON, ur1=ON, ur2=ON, ur3=ON)
    m.EncastreBC(name='FIXED_BASE', createStepName='Initial', region=a.sets['RP_BASE'])

    return m, n_shell, n_circ, -1.0


def add_loads(m, step, lc):
    a = m.rootAssembly
    L = LOADS[lc]
    m.ConcentratedForce(name='Q_V', createStepName=step, region=a.sets['TIP'],
                        cf1=L['Q'], cf2=-L['V'])
    if L['T'] != 0.0:
        m.Moment(name='M_T', createStepName=step, region=a.sets['TIP'], cm2=L['T'], cm3=-L['M'])
    else:
        m.Moment(name='M_T', createStepName=step, region=a.sets['TIP'], cm3=-L['M'])
    m.Gravity(name='SELF_WEIGHT', createStepName=step, comp2=-GRAV)


# =====================================================================
# Jobs
# =====================================================================
def job_done(job_name):
    sta = job_name + '.sta'
    if os.path.exists(sta) and os.path.exists(job_name + '.odb'):
        with open(sta, 'r') as f:
            return 'COMPLETED SUCCESSFULLY' in f.read().upper()
    return False


def mass_from_dat(job_name):
    try:
        with open(job_name + '.dat', 'r') as f:
            txt = f.read()
        mt = re.search(r'TOTAL MASS OF MODEL\s+([-+0-9.Ee]+)', txt)
        return float(mt.group(1)) if mt else -1.0
    except Exception:
        return -1.0


def run_job(model_name, job_name):
    if REUSE_FINISHED_JOBS and job_done(job_name):
        log('    (job %s already finished - results reused)' % job_name)
        return True, 0.0
    if job_name in mdb.jobs.keys():
        del mdb.jobs[job_name]
    j = mdb.Job(name=job_name, model=model_name, numCpus=NUM_CPUS, numDomains=NUM_CPUS,
                memory=90, memoryUnits=PERCENTAGE)
    t0 = time.time()
    j.submit(consistencyChecking=OFF)
    j.waitForCompletion()
    wall = time.time() - t0
    ok = False
    sta = job_name + '.sta'
    if os.path.exists(sta):
        with open(sta, 'r') as f:
            ok = 'COMPLETED SUCCESSFULLY' in f.read().upper()
    if not ok and os.path.exists(job_name + '.odb'):
        # buckle steps write no .sta increments on some versions: check the .msg/.log
        for ext in ('.log', '.msg'):
            if os.path.exists(job_name + ext):
                with open(job_name + ext, 'r') as f:
                    txt = f.read().upper()
                if 'COMPLETED' in txt and 'ERROR' not in txt.split('COMPLETED')[-1][:200]:
                    ok = True
    return ok, wall


def extract_la(job_name):
    odb = session.openOdb(name=job_name + '.odb', readOnly=True)
    try:
        fr = odb.steps['LA'].frames[-1]
        ra = odb.rootAssembly
        rf = fr.fieldOutputs['RF'].getSubset(region=ra.nodeSets['RP_BASE']).values[0].data
        rm = fr.fieldOutputs['RM'].getSubset(region=ra.nodeSets['RP_BASE']).values[0].data
        u = fr.fieldOutputs['U'].getSubset(region=ra.nodeSets['TIP']).values[0].data
        ur = fr.fieldOutputs['UR'].getSubset(region=ra.nodeSets['TIP']).values[0].data
        if SAVE_PICTURES:
            picture(odb, 'LA', -1, job_name + '_U')
    finally:
        odb.close()
    return {'RF1': rf[0], 'RF2': rf[1], 'RF3': rf[2], 'RM1': rm[0], 'RM2': rm[1], 'RM3': rm[2],
            'U1': u[0], 'U2': u[1], 'U3': u[2], 'UR1': ur[0], 'UR2': ur[1], 'UR3': ur[2]}


def extract_lba(job_name):
    odb = session.openOdb(name=job_name + '.odb', readOnly=True)
    modes = []
    try:
        inst = odb.rootAssembly.instances['TOWER-1']
        coords = {}
        for n in inst.nodes:
            coords[n.label] = n.coordinates
        step = odb.steps['LBA']
        first_mode_frame = None
        for k, fr in enumerate(step.frames):
            mt = re.search(r'EigenValue\s*=\s*([-+0-9.Ee]+)', fr.description)
            if not mt:
                continue
            ev = float(mt.group(1))
            # largest radial displacement U_rho (paper Eq. 8) -> its height y
            best, best_y = -1.0, 0.0
            fo = fr.fieldOutputs['U'].getSubset(region=inst)
            for v in fo.values:
                c = coords[v.nodeLabel]
                r0 = math.sqrt(c[0] ** 2 + c[2] ** 2)
                if r0 < 1.0:
                    continue
                urho = math.sqrt((c[0] + v.data[0]) ** 2 + (c[2] + v.data[2]) ** 2) - r0
                if abs(urho) > best:
                    best, best_y = abs(urho), c[1]
            modes.append((len(modes) + 1, ev, best_y, strake_at(best_y)))
            if first_mode_frame is None:
                first_mode_frame = k
        if SAVE_PICTURES and first_mode_frame is not None:
            picture(odb, 'LBA', first_mode_frame, job_name + '_mode1')
    finally:
        odb.close()
    return modes


def picture(odb, step_name, frame_index, file_name):
    try:
        vp = session.viewports[session.currentViewportName]
        vp.setValues(displayedObject=odb)
        steps = list(odb.steps.keys())
        si = steps.index(step_name)
        nfr = len(odb.steps[step_name].frames)
        fi = frame_index if frame_index >= 0 else nfr - 1
        vp.odbDisplay.setFrame(step=si, frame=fi)
        vp.odbDisplay.display.setValues(plotState=(CONTOURS_ON_DEF,))
        vp.odbDisplay.setPrimaryVariable(variableLabel='U', outputPosition=NODAL,
                                         refinement=(INVARIANT, 'Magnitude'))
        try:
            vp.viewportAnnotationOptions.setValues(triad=ON, title=OFF, state=OFF, compass=OFF,
                                                   legend=ON, legendBox=OFF)
            session.printOptions.setValues(vpDecorations=OFF, reduceColors=False)
            session.pngOptions.setValues(imageSize=(1600, 2000))
            vp.odbDisplay.commonOptions.setValues(visibleEdges=FEATURE)
        except Exception:
            pass
        vp.view.setValues(session.views['Iso'])
        vp.view.fitView()
        session.printToFile(fileName=file_name, format=PNG, canvasObjects=(vp,))
    except Exception as exc:
        log('  (picture not saved: %s)' % exc)


# =====================================================================
# Output files
# =====================================================================
LA_COLS = ['mesh_factor', 'n_shell_elements', 'N_circ', 'load_case', 'mass_t', 'mass_ref_t',
           'RF1_N', 'RF1_ref', 'RF2_N', 'RF2_ref', 'RF2_err_pct', 'RM2_Nmm', 'RM2_ref',
           'RM3_Nmm', 'RM3_ref', 'RM3_err_pct', 'U1_tip_mm', 'U1_ref', 'U1_err_pct',
           'U2_tip_mm', 'U2_ref', 'UR2_tip_rad', 'UR2_ref', 'UR3_tip_rad', 'UR3_ref', 'UR3_err_pct',
           'wall_time_s', 'status']
LBA_COLS = ['mesh_factor', 'n_shell_elements', 'N_circ', 'load_case', 'mode', 'eigenvalue',
            'eigenvalue_ref', 'err_pct', 'y_max_radial_buckle_mm', 'strake', 'wall_time_s', 'status']


def write_csv(name, cols, rows):
    with open(name, 'w') as f:
        f.write(','.join(cols) + '\n')
        for r in rows:
            f.write(','.join([str(r.get(c, '')) for c in cols]) + '\n')


def main():
    if not os.path.exists(WORK_DIR):
        os.makedirs(WORK_DIR)
    os.chdir(WORK_DIR)
    if os.path.exists('run_log.txt'):
        os.remove('run_log.txt')
    log('8-MW tower benchmark - LA and LBA  (script version 4: mass from .dat, finished jobs reused)')
    log('Shell height %.0f mm, load point at y = %.0f mm' % (H_SHELL, Y_TIP))

    la_rows, lba_rows = [], []
    for mf in MESH_FACTORS:
        for lc in LOAD_CASES:
            tag = 'm%03d_%s' % (int(round(mf * 100)), lc)
            # ---------------- LA ----------------
            if RUN_LA:
                row = {'mesh_factor': mf, 'load_case': lc, 'mass_ref_t': REF_MASS_T}
                try:
                    m, n_sh, n_c, mass = build_model('LA_' + tag, mf)
                    row.update({'n_shell_elements': n_sh, 'N_circ': n_c})
                    m.StaticStep(name='LA', previous='Initial', nlgeom=OFF)
                    m.fieldOutputRequests['F-Output-1'].setValues(variables=('S', 'U', 'UR', 'RF', 'RM'))
                    add_loads(m, 'LA', lc)
                    log('LA  %s: %d shell elements (N = %d)' % (tag, n_sh, n_c))
                    ok, wall = run_job('LA_' + tag, 'LA_' + tag)
                    del mdb.models['LA_' + tag]
                    row['wall_time_s'] = '%.0f' % wall
                    row['mass_t'] = '%.4f' % mass_from_dat('LA_' + tag)
                    if ok:
                        r = extract_la('LA_' + tag)
                        ref = REF_LA[lc]
                        row.update({
                            'RF1_N': fmt(r['RF1'], 6), 'RF1_ref': ref['RF1'],
                            'RF2_N': fmt(r['RF2'], 6), 'RF2_ref': ref['RF2'], 'RF2_err_pct': pct(r['RF2'], ref['RF2']),
                            'RM2_Nmm': fmt(r['RM2'], 5), 'RM2_ref': ref['RM2'],
                            'RM3_Nmm': fmt(r['RM3'], 6), 'RM3_ref': ref['RM3'], 'RM3_err_pct': pct(r['RM3'], ref['RM3']),
                            'U1_tip_mm': fmt(r['U1'], 6), 'U1_ref': ref['U1'], 'U1_err_pct': pct(r['U1'], ref['U1']),
                            'U2_tip_mm': fmt(r['U2'], 5), 'U2_ref': ref['U2'],
                            'UR2_tip_rad': fmt(r['UR2'], 5), 'UR2_ref': ref['UR2'],
                            'UR3_tip_rad': fmt(r['UR3'], 5), 'UR3_ref': ref['UR3'], 'UR3_err_pct': pct(r['UR3'], ref['UR3']),
                            'status': 'OK'})
                        log('    tip U1 = %.1f mm (paper %.0f), base RM3 = %.4g Nmm (paper %.3g), RF2 = %.4g N (paper %.3g)'
                            % (r['U1'], ref['U1'], r['RM3'], ref['RM3'], r['RF2'], ref['RF2']))
                    else:
                        row['status'] = 'FAILED (see .msg/.dat)'
                        log('    LA job failed')
                except Exception as exc:
                    row['status'] = 'ERROR: %s' % str(exc).replace(',', ';')
                    log('    LA ERROR: %s' % exc)
                la_rows.append(row)
                write_csv('la_results.csv', LA_COLS, la_rows)

            # ---------------- LBA ----------------
            if RUN_LBA:
                try:
                    m, n_sh, n_c, mass = build_model('LBA_' + tag, mf)
                    m.BuckleStep(name='LBA', previous='Initial', numEigen=NUM_EIGEN,
                                 eigensolver=LANCZOS, minEigen=0.0)
                    m.fieldOutputRequests['F-Output-1'].setValues(variables=('U',))
                    add_loads(m, 'LBA', lc)
                    log('LBA %s: %d shell elements (N = %d)' % (tag, n_sh, n_c))
                    ok, wall = run_job('LBA_' + tag, 'LBA_' + tag)
                    del mdb.models['LBA_' + tag]
                    if ok or os.path.exists('LBA_' + tag + '.odb'):
                        modes = extract_lba('LBA_' + tag)
                        for (k, ev, yb, stk) in modes:
                            refv = REF_LBA[lc][k - 1] if k <= len(REF_LBA[lc]) else None
                            lba_rows.append({'mesh_factor': mf, 'n_shell_elements': n_sh, 'N_circ': n_c,
                                             'load_case': lc, 'mode': k, 'eigenvalue': '%.4f' % ev,
                                             'eigenvalue_ref': refv if refv else '',
                                             'err_pct': pct(ev, refv) if refv else '',
                                             'y_max_radial_buckle_mm': '%.1f' % yb, 'strake': stk,
                                             'wall_time_s': '%.0f' % wall, 'status': 'OK'})
                        if modes:
                            log('    mode 1: R_cr = %.4f (paper %.3f), largest buckle at y = %.0f mm in %s (paper %.0f mm)'
                                % (modes[0][1], REF_LBA[lc][0], modes[0][2], modes[0][3], REF_LBA_MODE1_Y[lc]))
                        else:
                            log('    no eigenvalues found in the result file')
                    else:
                        lba_rows.append({'mesh_factor': mf, 'load_case': lc, 'status': 'FAILED'})
                        log('    LBA job failed')
                except Exception as exc:
                    lba_rows.append({'mesh_factor': mf, 'load_case': lc,
                                     'status': 'ERROR: %s' % str(exc).replace(',', ';')})
                    log('    LBA ERROR: %s' % exc)
                write_csv('lba_results.csv', LBA_COLS, lba_rows)

    # ---------------- summary ----------------
    with open('summary.txt', 'w') as f:
        f.write('8-MW tower benchmark (Sadowski & Seidel 2023) - LA and LBA\n\n')
        for r in la_rows:
            if r.get('status') == 'OK':
                f.write('LA  mesh %.2f %s: tip U1 %s mm (paper %s, %s %%), base RM3 %s (%s %%), '
                        'RF2 %s (%s %%), mass %s t (paper %.4f)\n'
                        % (r['mesh_factor'], r['load_case'], r['U1_tip_mm'], r['U1_ref'], r['U1_err_pct'],
                           r['RM3_Nmm'], r['RM3_err_pct'], r['RF2_N'], r['RF2_err_pct'], r['mass_t'], REF_MASS_T))
        f.write('\n')
        for r in lba_rows:
            if r.get('status') == 'OK' and r.get('mode') == 1:
                f.write('LBA mesh %.2f %s: R_cr %s (paper %s, %s %%), buckle at y = %s mm in %s\n'
                        % (r['mesh_factor'], r['load_case'], r['eigenvalue'], r['eigenvalue_ref'],
                           r['err_pct'], r['y_max_radial_buckle_mm'], r['strake']))
    log(open('summary.txt').read())
    try:
        mdb.saveAs(pathName='tower_benchmark_LA_LBA.cae')
    except Exception as exc:
        log('(cae not saved: %s)' % exc)
    log('Done. Results in %s' % os.getcwd())


main()
