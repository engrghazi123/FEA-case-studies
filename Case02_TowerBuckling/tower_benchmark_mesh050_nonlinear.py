# -*- coding: utf-8 -*-
# COARSE-MESH STUDY (8-MW benchmark): the same GMNA / GMNIA runs as Step 2, but with mesh factor 0.5
# (67,208 instead of 266,513 shell elements), on 1 core. Question: how much does a coarse mesh change the strength?
# Needs results_2024\LBA_m050_LC1.odb from Step 1 (its mode 1 is the dent shape for this mesh).
# Results: results_mesh050\nonlinear_results.csv (err_pct = difference to the paper, which used the fine mesh).
"""
(core copied from Step 1)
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
WORK_DIR = 'results'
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
# STEP 2 SETTINGS - nonlinear analyses (MNA, GMNA, GMNIA)
# =====================================================================
WORK_DIR = 'results_mesh050'   # coarse-mesh study (the paper-mesh results stay in results_step2)
MESH_FACTOR = 0.5            # half the elements in each direction: 67,208 S4R instead of 266,513
NUM_CPUS = 2                 # 2 cores (server rule: at most 2 per job)
MAX_INC_NL = 120             # the peak comes within about 20-70 increments; no need to trace the collapse to 300
FY = 345.0                   # MPa, ideal elastic - perfectly plastic (no hardening)

# Runs in this order (results are saved after each one; finished runs are reused).
# (analysis, load case, imperfection sign s (+1 / -1 / 0), quality class)
RUNS = [                      # coarse-mesh study: the perfect tower and the three outward dents, load case LC1
    ('GMNA',  'LC1',  0, '-'),
    ('GMNIA', 'LC1', +1, 'A'),
    ('GMNIA', 'LC1', +1, 'C'),
    ('GMNIA', 'LC1', +1, 'B'),
]

# Imperfection: LC1 LBA mode 1 (paper Section 8.3, Tables 5-6)
DELTA0 = {'A': 4.87, 'B': 8.12, 'C': 13.0}      # target tolerance amplitude delta_0 [mm]
C_DELTA = {+1: 0.57, -1: 0.54}                   # calibration factor c_delta (paper)
PAPER_SF = {(+1, 'A'): 2.79, (+1, 'B'): 4.65, (+1, 'C'): 7.44,
            (-1, 'A'): -2.63, (-1, 'B'): -4.38, (-1, 'C'): -7.01}

REF_NL = {('MNA', 'LC1', 0, '-'): 1.807, ('MNA', 'LC2', 0, '-'): 1.868,
          ('GMNA', 'LC1', 0, '-'): 1.167, ('GMNA', 'LC2', 0, '-'): 1.256,
          ('GMNIA', 'LC1', +1, 'A'): 1.061, ('GMNIA', 'LC1', +1, 'B'): 0.928, ('GMNIA', 'LC1', +1, 'C'): 0.823,
          ('GMNIA', 'LC1', -1, 'A'): 1.056, ('GMNIA', 'LC1', -1, 'B'): 0.916, ('GMNIA', 'LC1', -1, 'C'): 0.812,
          ('GMNIA', 'LC2', +1, 'A'): 1.131, ('GMNIA', 'LC2', +1, 'B'): 0.989, ('GMNIA', 'LC2', +1, 'C'): 0.880,
          ('GMNIA', 'LC2', -1, 'A'): 1.123, ('GMNIA', 'LC2', -1, 'B'): 0.979, ('GMNIA', 'LC2', -1, 'C'): 0.867}

IMP_JOB = 'LBA_IMP_LC1'
STEP1_DIR = 'results_2024'      # Step 1 results on Abaqus 2024 (its LBA mode 1 is reused as the imperfection shape)


def job_done(job_name):
    """Step 2: a job counts as done if it has a result file and is not running (.lck gone)."""
    return os.path.exists(job_name + '.odb') and os.path.exists(job_name + '.sta') \
        and not os.path.exists(job_name + '.lck')


def insert_keyword_after(m, startswith_text, text, before=False):
    """Insert a keyword block after (or before) the first block that starts with the given text."""
    kb = m.keywordBlock
    kb.synchVersions(storeNodesAndElements=False)
    for i, b in enumerate(kb.sieBlocks):
        lines = [ln.strip().lower() for ln in b.strip().splitlines()]
        if any([ln.startswith(startswith_text.lower()) for ln in lines]):
            if before and not lines[0].startswith(startswith_text.lower()):
                raise RuntimeError('cannot insert before "%s": it is not at the start of its block' % startswith_text)
            kb.insert(i - 1 if before else i, text)
            return True
    raise RuntimeError('keyword block "%s" not found' % startswith_text)


def run_imperfection_lba():
    """LBA of LC1 (Lanczos). Returns the mode shape of the lowest positive mode
    {node label: (u1, u2, u3)}, its peak radial displacement delta_m and the sign of that peak."""
    src = IMP_JOB
    step1_odb = os.path.join('..', STEP1_DIR, 'LBA_m%03d_LC1' % int(round(MESH_FACTOR * 100)))
    if os.path.exists(step1_odb + '.odb') and os.path.exists(step1_odb + '.sta'):
        src = step1_odb                       # same model and mesh, already verified against the paper
        log('Imperfection shape taken from the Step 1 buckling result: %s.odb' % step1_odb)
    elif not (REUSE_FINISHED_JOBS and job_done(IMP_JOB)):
        m, n_sh, n_c, _ = build_model(IMP_JOB, MESH_FACTOR)
        m.BuckleStep(name='LBA', previous='Initial', numEigen=10, eigensolver=LANCZOS, minEigen=0.0)
        m.fieldOutputRequests['F-Output-1'].setValues(variables=('U',))
        add_loads(m, 'LBA', 'LC1')
        log('LBA for the imperfection shape (%d shell elements)' % n_sh)
        ok, wall = run_job(IMP_JOB, IMP_JOB)
        del mdb.models[IMP_JOB]
        if not ok:
            raise RuntimeError('imperfection LBA failed')
    odb = session.openOdb(name=src + '.odb', readOnly=True)
    try:
        inst = odb.rootAssembly.instances['TOWER-1']
        coords = {}
        for n in inst.nodes:
            coords[n.label] = n.coordinates
        eig = []
        for f in odb.steps['LBA'].frames:
            mt = re.search(r'EigenValue\s*=\s*([-+0-9.Ee]+)', f.description)
            if mt:
                eig.append((float(mt.group(1)), f))
        log('    eigenvalues found: ' + ', '.join(['%.4f' % e for e, _ in eig]))
        pos = [(k + 1, e, f) for k, (e, f) in enumerate(eig) if e > 0]
        if not pos:
            raise RuntimeError('no positive buckling eigenvalue found in %s.odb - see its .msg file' % src)
        mode_no, ev, fr = min(pos, key=lambda x: x[1])
        shape = {}
        best, best_val, best_y = -1.0, 0.0, 0.0
        for v in fr.fieldOutputs['U'].getSubset(region=inst).values:
            shape[v.nodeLabel] = (v.data[0], v.data[1], v.data[2])
            c = coords[v.nodeLabel]
            r0 = math.sqrt(c[0] ** 2 + c[2] ** 2)
            if r0 < 1.0:
                continue
            urho = math.sqrt((c[0] + v.data[0]) ** 2 + (c[2] + v.data[2]) ** 2) - r0
            if abs(urho) > best:
                best, best_val, best_y = abs(urho), urho, c[1]
    finally:
        odb.close()
    sign0 = 1.0 if best_val >= 0 else -1.0
    log('Imperfection mode: mode %d, R_cr = %.4f, peak radial displacement %.4f at y = %.0f mm (%s), '
        'sign as computed = %+d' % (mode_no, ev, best_val, best_y, strake_at(best_y), int(sign0)))
    return best, sign0, shape


def write_imperfect_input(model_name, job_name, shape, sf):
    """Write the input file of the model, then move every TOWER node by sf x mode shape
    (same result as *IMPERFECTION) and write job_name.inp."""
    base = job_name + '_perfect'
    if base in mdb.jobs.keys():
        del mdb.jobs[base]
    jb = mdb.Job(name=base, model=model_name)
    jb.writeInput(consistencyChecking=OFF)
    with open(base + '.inp', 'r') as f:
        lines = f.readlines()
    out, in_part, in_node, moved = [], False, False, 0
    for ln in lines:
        t = ln.strip().lower()
        if t.startswith('*'):
            if t.startswith('*part') and 'name=tower' in t.replace(' ', ''):
                in_part = True
            elif t.startswith('*end part'):
                in_part = False
            in_node = in_part and (t == '*node' or t.startswith('*node,'))
            out.append(ln)
            continue
        if in_node and t:
            parts = ln.split(',')
            lab = int(parts[0])
            u = shape.get(lab)
            if u is not None:
                x = float(parts[1]) + sf * u[0]
                y = float(parts[2]) + sf * u[1]
                z = float(parts[3]) + sf * u[2]
                out.append('%d, %.8f, %.8f, %.8f\n' % (lab, x, y, z))
                moved += 1
                continue
        out.append(ln)
    with open(job_name + '.inp', 'w') as f:
        f.writelines(out)
    try:
        os.remove(base + '.inp')
    except Exception:
        pass
    return moved


def run_input_job(job_name):
    """Run an existing job_name.inp (same settings as run_job)."""
    if REUSE_FINISHED_JOBS and job_done(job_name):
        log('    (job %s already finished - results reused)' % job_name)
        return True, 0.0
    if job_name in mdb.jobs.keys():
        del mdb.jobs[job_name]
    j = mdb.JobFromInputFile(name=job_name, inputFileName=job_name + '.inp', numCpus=NUM_CPUS,
                             numDomains=NUM_CPUS, memory=90, memoryUnits=PERCENTAGE)
    t0 = time.time()
    j.submit()
    j.waitForCompletion()
    wall = time.time() - t0
    ok = False
    if os.path.exists(job_name + '.sta'):
        with open(job_name + '.sta', 'r') as f:
            ok = 'COMPLETED SUCCESSFULLY' in f.read().upper()
    return ok, wall


def riks_lpf(job_name, Q):
    """Load proportionality factor history from the base reaction: LPF = -RF1 / Q."""
    odb = session.openOdb(name=job_name + '.odb', readOnly=True)
    out = {'lpf': [], 'u1': []}
    try:
        step = odb.steps['RIKS']
        for key in step.historyRegions.keys():
            hr = step.historyRegions[key]
            if 'RF1' in hr.historyOutputs.keys():
                out['lpf'] = [-d[1] / Q for d in hr.historyOutputs['RF1'].data]
            if 'U1' in hr.historyOutputs.keys():
                out['u1'] = [d[1] for d in hr.historyOutputs['U1'].data]
        if SAVE_PICTURES:
            picture(odb, 'RIKS', -1, job_name + '_final')
    finally:
        odb.close()
    return out


NL_COLS = ['run', 'job', 'analysis', 'load_case', 'imperfection_sign', 'FTQC', 'SF_used_mm', 'SF_paper_mm',
           'n_increments', 'LPF_max', 'LPF_last', 'tip_U1_at_max_mm', 'LPF_ref', 'err_pct', 'wall_time_s', 'status']


def main():
    if not os.path.exists(WORK_DIR):
        os.makedirs(WORK_DIR)
    os.chdir(WORK_DIR)
    if os.path.exists('run_log.txt'):
        os.remove('run_log.txt')
    log('8-MW tower benchmark - STEP 2: MNA, GMNA, GMNIA (coarse-mesh study, based on script version 4: imperfection shape from the Step 1 LBA), mesh factor %.2f' % MESH_FACTOR)

    delta_m, sign0, shape = None, 1.0, None
    if any([r[0] == 'GMNIA' for r in RUNS]):
        delta_m, sign0, shape = run_imperfection_lba()

    rows = []
    for i, (ana, lc, s, q) in enumerate(RUNS):
        tag = '%s_%s' % (ana, lc) + ('' if ana != 'GMNIA' else '_%s%s' % ('p' if s > 0 else 'm', q))
        row = {'run': i + 1, 'job': tag, 'analysis': ana, 'load_case': lc,
               'imperfection_sign': s if s else '', 'FTQC': q, 'LPF_ref': REF_NL.get((ana, lc, s, q), '')}
        try:
            m, n_sh, n_c, _ = build_model(tag, MESH_FACTOR)
            m.materials['STEEL'].Plastic(table=((FY, 0.0),))
            if ana == 'MNA':
                m.StaticRiksStep(name='RIKS', previous='Initial', nlgeom=OFF, maxNumInc=100,
                                 initialArcInc=0.1, maxArcInc=0.1, minArcInc=1e-08)
            else:
                m.StaticRiksStep(name='RIKS', previous='Initial', nlgeom=ON, maxNumInc=MAX_INC_NL,
                                 initialArcInc=0.05, maxArcInc=0.05, minArcInc=1e-08, maxLPF=3.0)
            m.fieldOutputRequests['F-Output-1'].setValues(variables=('S', 'PEEQ', 'U', 'UR', 'RF', 'RM'),
                                                         frequency=10)
            a = m.rootAssembly
            m.HistoryOutputRequest(name='H-BASE', createStepName='RIKS', variables=('RF1', 'RF2', 'RM3'),
                                   region=a.sets['RP_BASE'], frequency=1)
            m.HistoryOutputRequest(name='H-TIP', createStepName='RIKS', variables=('U1', 'U2'),
                                   region=a.sets['TIP'], frequency=1)
            add_loads(m, 'RIKS', lc)
            if ana == 'GMNIA':
                sf = s * sign0 * DELTA0[q] * (1.0 / delta_m) * C_DELTA[s]
                row['SF_used_mm'] = '%.3f' % sf
                row['SF_paper_mm'] = PAPER_SF.get((s, q), '')
            log('%s: %d shell elements, %s' % (tag, n_sh, 'SF = %s mm' % row.get('SF_used_mm') if ana == 'GMNIA' else 'perfect shell'))
            if ana == 'GMNIA':
                if not (REUSE_FINISHED_JOBS and job_done(tag)):
                    moved = write_imperfect_input(tag, tag, shape, sf)
                    log('    imperfection applied to %d nodes' % moved)
                    if moved == 0:
                        raise RuntimeError('no nodes were moved - imperfection not applied')
                ok, wall = run_input_job(tag)
            else:
                ok, wall = run_job(tag, tag)
            del mdb.models[tag]
            row['wall_time_s'] = '%.0f' % wall
            if os.path.exists(tag + '.odb'):
                h = riks_lpf(tag, LOADS[lc]['Q'])
                lpf = h['lpf']
                if lpf:
                    k = lpf.index(max(lpf))
                    row.update({'n_increments': len(lpf) - 1, 'LPF_max': '%.4f' % max(lpf),
                                'LPF_last': '%.4f' % lpf[-1],
                                'tip_U1_at_max_mm': '%.1f' % h['u1'][k] if len(h['u1']) > k else ''})
                    res = lpf[-1] if ana == 'MNA' else max(lpf)       # MNA: last of 100 increments (paper)
                    if row['LPF_ref'] != '':
                        row['err_pct'] = pct(res, row['LPF_ref'])
                    row['status'] = 'OK' if ok else 'ENDED EARLY (normal after buckling - check)'
                    log('    %s = %.4f (paper %s), %d increments, last LPF %.4f'
                        % ('R_pl (last increment)' if ana == 'MNA' else 'max LPF', res, row['LPF_ref'],
                           len(lpf) - 1, lpf[-1]))
                else:
                    row['status'] = 'NO HISTORY DATA'
                    log('    no load history found')
            else:
                row['status'] = 'FAILED (see .msg/.dat)'
                log('    job failed before writing results')
        except Exception as exc:
            row['status'] = 'ERROR: %s' % str(exc).replace(',', ';')
            log('    ERROR: %s' % exc)
        rows.append(row)
        with open('nonlinear_results.csv', 'w') as f:
            f.write(','.join(NL_COLS) + '\n')
            for r in rows:
                f.write(','.join([str(r.get(c, '')) for c in NL_COLS]) + '\n')

    with open('summary_step2.txt', 'w') as f:
        f.write('8-MW tower benchmark - nonlinear analyses (paper values in brackets)\n')
        for r in rows:
            f.write('%-24s LPF_max %s  LPF_last %s  (paper %s, %s %%)  [%s]\n'
                    % (r['job'], r.get('LPF_max', '-'), r.get('LPF_last', '-'), r.get('LPF_ref', ''),
                       r.get('err_pct', ''), r.get('status', '')))
    log(open('summary_step2.txt').read())
    log('Done. Results in %s' % os.getcwd())


main()
