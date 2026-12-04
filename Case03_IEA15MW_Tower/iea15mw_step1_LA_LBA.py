# -*- coding: utf-8 -*-
"""
Flagship 1 - Part B, step 1: IEA 15 MW reference tower (monopile version)
Linear analysis (LA) and linear buckling analysis (LBA) in Abaqus, with a mesh study.

Same verified method as the 8-MW benchmark (Case02_TowerBuckling, Sadowski & Seidel 2023):
  S4R shell of revolution, base tied to a fixed centre point, loads at the tower top.

DATA (all public)
  Geometry : data/iea15mw_tower_geometry.csv  (IEA-15-240-RWT windIO file, GitHub)
  Loads    : data/iea15mw_load_case.csv       (simplified ULS case from NREL/TP-5000-75698 charts)
  Mass check: tower mass 860 t in NREL/TP-5000-75698 Table 1-1 (2020 geometry, incl. 7 % outfitting)

WHAT THE SCRIPT DOES
  1. Reads the 10 tower sections (outer diameter + wall thickness) from the CSV.
     The shell is modelled at its mid-surface. At a thickness change the outer surface is
     continuous, so the mid-surface steps by (t1 - t2)/2 (max. 3 mm on a 5 m radius);
     we use the mean mid-surface radius at each joint (error < 0.06 % of the radius).
  2. Top: the tower-top edge is tied (kinematic coupling) to a centre point = stiff yaw-bearing flange.
     Base: the bottom edge is tied to a fully fixed centre point (tower fixed on the monopile flange).
  3. For each mesh level:
       LA  - linear static -> base reactions and top deflection, checked against hand values
       LBA - linear buckling (Lanczos, 10 modes, positive only) -> load factors and the height of
             the largest buckle; the first mode is the imperfection shape for step 2 (GMNIA)
     All loads, including self-weight, are scaled together (as in the benchmark).
  4. Writes la_results.csv, lba_results.csv, summary.txt and pictures into WORK_DIR.

HAND CHECKS (computed by this script, written to summary.txt)
  - tower mass (thin-shell integral),
  - base moment M + F*H, base axial force V + tower weight,
  - top deflection from beam theory (bending only, no shear / ovalisation -> shell gives a little more),
  - rough LBA estimate: classical cylinder buckling stress 0.605*E*t/r against the
    bending + axial stress, lowest along the height (the shell LBA should be about equal or higher).

MESH LEVELS
  mesh factor 1.0 = the same element size rule as the 8-MW benchmark paper mesh, scaled with sqrt(r*t):
  meridional size 0.172*sqrt(r*t), circumferential size 0.344*sqrt(r*t) (worst section decides N).
  0.5 -> about 129,000 elements, 0.75 -> about 293,000, 1.0 -> about 515,000.

HOW TO RUN: double-click run_step1_LA_LBA.bat  (uses Abaqus 2024)
UNITS: mm, N, MPa, tonne, s.   Axis 2 (y) = tower axis, y = 0 at the tower base (z = 15 m).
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
try:
    import builtins as _bi          # Python 3
except ImportError:
    import __builtin__ as _bi       # Python 2
pysum = _bi.sum                     # Abaqus replaces 'sum'; use Python's own

# =====================================================================
# USER SETTINGS
# =====================================================================
MESH_FACTORS = [0.5, 0.75, 1.0]   # coarse first; finished jobs are reused if you run again
RUN_LA = True
RUN_LBA = True
NUM_EIGEN = 10
LBA_MAX_EIGEN = 20.0         # search for buckling load factors between 0 and this value
LBA_JOB_PREFIX = 'LBA2_'     # new job names: the version-2 LBA jobs found no eigenvalues
NUM_CPUS = 2
WORK_DIR = 'results_step1'
SAVE_PICTURES = True
REUSE_FINISHED_JOBS = True
GEOM_CSV = os.path.join('data', 'iea15mw_tower_geometry.csv')
LOAD_CSV = os.path.join('data', 'iea15mw_load_case.csv')
# =====================================================================

# ---- Material (NREL/TP-5000-75698 and the windIO file) ---------------
E_MOD = 200000.0          # MPa
NU = 0.3
RHO_STEEL = 7800.0        # kg/m^3
OUTFITTING = 1.07         # +7 % for flanges, platforms, welds (report)
RHO = RHO_STEEL * OUTFITTING * 1.0e-12   # tonne/mm^3
GRAV = 9810.0             # mm/s^2
REF_MASS_REPORT_T = 860.0 # NREL report Table 1-1 (2020 geometry)

# ---- Mesh rule from the 8-MW benchmark paper mesh --------------------
C_MERID = 0.172
C_CIRC = 0.344


# =====================================================================
# Input files
# =====================================================================
def read_geometry(path):
    """Returns sections [(name, z0, z1, D0, D1, t)] in mm, bottom to top."""
    rows = []
    with open(path, 'r') as f:
        for line in f:
            line = line.strip()
            if not line or line.startswith('#') or line.lower().startswith('z'):
                continue
            z, d, t = [float(v) for v in line.split(',')[:3]]
            rows.append((z * 1000.0, d * 1000.0, t))
    groups = []                       # consecutive rows with the same wall thickness
    for r in rows:
        if groups and abs(groups[-1][-1][2] - r[2]) < 1e-9:
            groups[-1].append(r)
        else:
            groups.append([r])
    sections = []
    for k, g in enumerate(groups):
        if len(g) < 2:
            raise RuntimeError('Section %d has only one point in %s' % (k + 1, path))
        z0 = sections[-1][2] if sections else g[0][0]     # start where the section below ends
        sections.append(('S%02d' % (k + 1), z0, g[-1][0], g[0][1], g[-1][1], g[0][2]))
    return sections


def read_loads(path):
    vals = {}
    with open(path, 'r') as f:
        for line in f:
            line = line.strip()
            if not line or line.startswith('#') or line.lower().startswith('name'):
                continue
            parts = line.split(',')
            vals[parts[0].strip()] = float(parts[1])
    need = ['F_top_N', 'M_top_Nmm', 'V_top_N']
    for k in need:
        if k not in vals:
            raise RuntimeError('%s missing in %s' % (k, path))
    return vals


SECTIONS = read_geometry(GEOM_CSV)
LOADS = read_loads(LOAD_CSV)
Z_BASE = SECTIONS[0][1]
H = SECTIONS[-1][2] - Z_BASE                 # 129,386 mm
SEC_Y = {}                                   # name -> (y_bottom, y_top)
for (nm, z0, z1, d0, d1, t) in SECTIONS:
    SEC_Y[nm] = (z0 - Z_BASE, z1 - Z_BASE)


def mid_radius_points():
    """Meridian points (r_mid, y) bottom to top."""
    pts = []
    n = len(SECTIONS)
    for k, (nm, z0, z1, d0, d1, t) in enumerate(SECTIONS):
        if k == 0:
            pts.append((d0 / 2.0 - t / 2.0, 0.0))
        t_above = SECTIONS[k + 1][5] if k < n - 1 else t
        pts.append((d1 / 2.0 - (t + t_above) / 4.0, z1 - Z_BASE))
    return pts


MER_PTS = mid_radius_points()


def section_at(y):
    for (nm, z0, z1, d0, d1, t) in SECTIONS:
        yb, yt = SEC_Y[nm]
        if yb - 1e-6 <= y <= yt + 1e-6:
            return nm
    return '?'


def geom_at(y):
    """mid-surface radius and thickness at height y (linear between meridian points)."""
    for k in range(len(SECTIONS)):
        yb, yt = MER_PTS[k][1], MER_PTS[k + 1][1]
        if yb - 1e-6 <= y <= yt + 1e-6:
            s = (y - yb) / (yt - yb)
            return MER_PTS[k][0] + s * (MER_PTS[k + 1][0] - MER_PTS[k][0]), SECTIONS[k][5]
    raise ValueError('y outside tower: %g' % y)


# =====================================================================
# Hand checks
# =====================================================================
def hand_checks():
    F, M, V = LOADS['F_top_N'], LOADS['M_top_Nmm'], LOADS['V_top_N']
    n = 4000
    dy = H / n
    ys = [i * dy for i in range(n + 1)]
    w_above = [0.0] * (n + 1)           # tower weight above y
    mass = 0.0
    for i in range(n - 1, -1, -1):
        r, t = geom_at(ys[i] + dy / 2.0)
        dm = RHO * 2.0 * math.pi * r * t * dy
        mass += dm
        w_above[i] = w_above[i + 1] + dm * GRAV
    defl, lam_min, y_lam = 0.0, 1e30, 0.0
    for i, y in enumerate(ys):
        r, t = geom_at(y)
        inertia = math.pi * r ** 3 * t
        m_y = M + F * (H - y)
        wgt = 1.0 if i in (0, n) else (4.0 if i % 2 else 2.0)
        defl += wgt * m_y / (E_MOD * inertia) * (H - y)
        sig = m_y / (math.pi * r * r * t) + (V + w_above[i]) / (2.0 * math.pi * r * t)
        lam = 0.605 * E_MOD * t / r / sig
        if lam < lam_min:
            lam_min, y_lam = lam, y
    defl *= dy / 3.0
    return {'mass_t': mass, 'RF1': -F, 'RF2': V + w_above[0], 'RM3': M + F * H,
            'U1': defl, 'lba_hand': lam_min, 'lba_hand_y': y_lam}


HAND = hand_checks()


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
def mesh_numbers(mesh_factor):
    cm, cc = C_MERID / mesh_factor, C_CIRC / mesh_factor
    n_circ = 0.0
    n_mer = {}
    for (nm, z0, z1, d0, d1, t) in SECTIONS:
        rm = (d0 + d1) / 4.0 - t / 2.0
        n_circ = max(n_circ, 2.0 * math.pi * rm / (cc * math.sqrt(rm * t)))
        n_mer[nm] = int(math.ceil((z1 - z0) / (cm * math.sqrt(rm * t))))
    n_circ = int(math.ceil(n_circ / 4.0) * 4)
    return n_circ, n_mer


def build_model(name, mesh_factor):
    if name in mdb.models.keys():
        del mdb.models[name]
    m = mdb.Model(name=name)
    big = 8000.0

    # --- Shell of revolution (meridian in the x-y plane, revolved about y) ---
    s = m.ConstrainedSketch(name='meridian', sheetSize=400000.0)
    s.ConstructionLine(point1=(0.0, -1000.0), point2=(0.0, 1000.0))
    for i in range(len(MER_PTS) - 1):
        s.Line(point1=MER_PTS[i], point2=MER_PTS[i + 1])
    p = m.Part(name='TOWER', dimensionality=THREE_D, type=DEFORMABLE_BODY)
    p.BaseShellRevolve(sketch=s, angle=360.0, flipRevolveDirection=OFF)

    # cut at any section joint that has no circular edge (collinear lines get merged)
    for (nm, z0, z1, d0, d1, t) in SECTIONS[:-1]:
        yj = SEC_Y[nm][1]
        if len(p.edges.getByBoundingBox(xMin=-big, xMax=big, yMin=yj - 0.5, yMax=yj + 0.5,
                                        zMin=-big, zMax=big)) > 0:
            continue
        dp = p.DatumPlaneByPrincipalPlane(principalPlane=XZPLANE, offset=yj)
        p.PartitionFaceByDatumPlane(datumPlane=p.datums[dp.id], faces=p.faces)

    # --- Material and sections ---
    mat = m.Material(name='STEEL')
    mat.Elastic(table=((E_MOD, NU),))
    mat.Density(table=((RHO,),))
    for (nm, z0, z1, d0, d1, t) in SECTIONS:
        sec = 'SHELL_' + nm
        m.HomogeneousShellSection(name=sec, preIntegrate=OFF, material='STEEL',
                                  thicknessType=UNIFORM, thickness=float(t),
                                  idealization=NO_IDEALIZATION, poissonDefinition=DEFAULT,
                                  integrationRule=SIMPSON, numIntPts=5)
        yb, yt = SEC_Y[nm]
        faces = p.faces.getByBoundingBox(xMin=-big, xMax=big, yMin=yb - 1.0, yMax=yt + 1.0,
                                         zMin=-big, zMax=big)
        if len(faces) != 1:
            raise RuntimeError('Expected one face for %s, found %d' % (nm, len(faces)))
        p.Set(name=nm, faces=faces)
        p.SectionAssignment(region=p.sets[nm], sectionName=sec, offsetType=MIDDLE_SURFACE)

    # --- Mesh ---
    n_circ, n_mer = mesh_numbers(mesh_factor)
    techniques = {}
    for (nm, z0, z1, d0, d1, t) in SECTIONS:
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
    log('    mesh technique per section: ' + ', '.join(['%s %s' % (s_[0], techniques[s_[0]]) for s_ in SECTIONS]))
    p.setElementType(regions=(p.faces,), elemTypes=(
        mesh.ElemType(elemCode=S4R, elemLibrary=STANDARD, secondOrderAccuracy=OFF,
                      hourglassControl=DEFAULT),
        mesh.ElemType(elemCode=S3R, elemLibrary=STANDARD)))
    for (nm, z0, z1, d0, d1, t) in SECTIONS:
        face = p.sets[nm].faces[0]
        for eid in face.getEdges():
            e = p.edges[eid]
            if len(e.getVertices()) == 1:                 # full circle
                p.seedEdgeByNumber(edges=(e,), number=n_circ, constraint=FIXED)
            else:                                        # seam line (meridian)
                p.seedEdgeByNumber(edges=(e,), number=n_mer[nm], constraint=FIXED)
    p.generateMesh()
    n_shell = len(p.elements)
    n_expected = n_circ * pysum([n_mer[k] for k in n_mer])
    log('    shell elements: %d (structured target %d), N around = %d' % (n_shell, n_expected, n_circ))
    if n_shell == 0:
        raise RuntimeError('Mesh generation failed')

    # --- Assembly: centre points at base and top ---
    a = m.rootAssembly
    a.DatumCsysByDefault(CARTESIAN)
    it = a.Instance(name='TOWER-1', part=p, dependent=ON)
    top_edges = it.edges.getByBoundingBox(xMin=-big, xMax=big, yMin=H - 1.0, yMax=H + 1.0,
                                          zMin=-big, zMax=big)
    bot_edges = it.edges.getByBoundingBox(xMin=-big, xMax=big, yMin=-1.0, yMax=1.0,
                                          zMin=-big, zMax=big)
    a.Surface(name='SHELL_TOP', side1Edges=top_edges)
    a.Surface(name='SHELL_BOT', side1Edges=bot_edges)
    rp_b = a.ReferencePoint(point=(0.0, 0.0, 0.0))
    a.Set(name='RP_BASE', referencePoints=(a.referencePoints[rp_b.id],))
    rp_t = a.ReferencePoint(point=(0.0, H, 0.0))
    a.Set(name='TIP', referencePoints=(a.referencePoints[rp_t.id],))
    m.Coupling(name='TOP_COUPLING', controlPoint=a.sets['TIP'], surface=a.surfaces['SHELL_TOP'],
               influenceRadius=WHOLE_SURFACE, couplingType=KINEMATIC,
               u1=ON, u2=ON, u3=ON, ur1=ON, ur2=ON, ur3=ON)
    m.Coupling(name='BASE_COUPLING', controlPoint=a.sets['RP_BASE'], surface=a.surfaces['SHELL_BOT'],
               influenceRadius=WHOLE_SURFACE, couplingType=KINEMATIC,
               u1=ON, u2=ON, u3=ON, ur1=ON, ur2=ON, ur3=ON)
    m.EncastreBC(name='FIXED_BASE', createStepName='Initial', region=a.sets['RP_BASE'])
    return m, n_shell, n_circ


def add_loads(m, step):
    a = m.rootAssembly
    # F along +x; moment about z in the same sense as the moment of F; V downward
    m.ConcentratedForce(name='F_V', createStepName=step, region=a.sets['TIP'],
                        cf1=LOADS['F_top_N'], cf2=-LOADS['V_top_N'])
    m.Moment(name='M_TOP', createStepName=step, region=a.sets['TIP'], cm3=-LOADS['M_top_Nmm'])
    m.Gravity(name='SELF_WEIGHT', createStepName=step, comp2=-GRAV)


# =====================================================================
# Jobs
# =====================================================================
def job_done(job_name):
    if not os.path.exists(job_name + '.odb'):
        return False
    for ext in ('.sta', '.log'):
        if os.path.exists(job_name + ext):
            with open(job_name + ext, 'r') as f:
                if 'COMPLETED' in f.read().upper():
                    return True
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
    return job_done(job_name), wall


def extract_la(job_name):
    odb = session.openOdb(name=job_name + '.odb', readOnly=True)
    try:
        fr = odb.steps['LA'].frames[-1]
        ra = odb.rootAssembly
        rf = fr.fieldOutputs['RF'].getSubset(region=ra.nodeSets['RP_BASE']).values[0].data
        rm = fr.fieldOutputs['RM'].getSubset(region=ra.nodeSets['RP_BASE']).values[0].data
        u = fr.fieldOutputs['U'].getSubset(region=ra.nodeSets['TIP']).values[0].data
        # largest von Mises stress and its height
        inst = ra.instances['TOWER-1']
        coords = {}
        for n in inst.nodes:
            coords[n.label] = n.coordinates
        el_y = {}
        for e in inst.elements:
            el_y[e.label] = pysum([coords[k][1] for k in e.connectivity]) / len(e.connectivity)
        smax, ysmax = 0.0, 0.0
        for v in fr.fieldOutputs['S'].getSubset(region=inst).values:
            if v.mises > smax:
                smax, ysmax = v.mises, el_y.get(v.elementLabel, 0.0)
        if SAVE_PICTURES:
            picture(odb, 'LA', -1, job_name + '_U', 'U')
    finally:
        odb.close()
    return {'RF1': rf[0], 'RF2': rf[1], 'RM3': rm[2], 'U1': u[0], 'U2': u[1],
            'S_max': smax, 'y_S_max': ysmax}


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
            best, best_y = -1.0, 0.0
            for v in fr.fieldOutputs['U'].getSubset(region=inst).values:
                c = coords[v.nodeLabel]
                r0 = math.sqrt(c[0] ** 2 + c[2] ** 2)
                if r0 < 1.0:
                    continue
                urho = math.sqrt((c[0] + v.data[0]) ** 2 + (c[2] + v.data[2]) ** 2) - r0
                if abs(urho) > best:
                    best, best_y = abs(urho), c[1]
            modes.append((len(modes) + 1, ev, best_y, section_at(best_y)))
            if first_mode_frame is None:
                first_mode_frame = k
        if SAVE_PICTURES and first_mode_frame is not None:
            picture(odb, 'LBA', first_mode_frame, job_name + '_mode1', 'U')
    finally:
        odb.close()
    return modes


def picture(odb, step_name, frame_index, file_name, var):
    try:
        vp = session.viewports[session.currentViewportName]
        vp.setValues(displayedObject=odb)
        steps = list(odb.steps.keys())
        si = steps.index(step_name)
        nfr = len(odb.steps[step_name].frames)
        fi = frame_index if frame_index >= 0 else nfr - 1
        vp.odbDisplay.setFrame(step=si, frame=fi)
        vp.odbDisplay.display.setValues(plotState=(CONTOURS_ON_DEF,))
        vp.odbDisplay.setPrimaryVariable(variableLabel=var, outputPosition=NODAL,
                                         refinement=(INVARIANT, 'Magnitude'))
        try:
            vp.viewportAnnotationOptions.setValues(triad=ON, title=OFF, state=OFF, compass=OFF,
                                                   legend=ON, legendBox=OFF)
            session.printOptions.setValues(vpDecorations=OFF, reduceColors=False)
            session.pngOptions.setValues(imageSize=(1200, 2400))
            vp.odbDisplay.commonOptions.setValues(visibleEdges=FEATURE)
        except Exception:
            pass
        vp.view.setValues(session.views['Front'])
        vp.view.fitView()
        session.printToFile(fileName=file_name, format=PNG, canvasObjects=(vp,))
    except Exception as exc:
        log('  (picture not saved: %s)' % exc)


# =====================================================================
# Output
# =====================================================================
LA_COLS = ['mesh_factor', 'n_shell_elements', 'N_circ', 'mass_t', 'mass_hand_t', 'mass_report_t',
           'RF1_N', 'RF1_hand', 'RF2_N', 'RF2_hand', 'RF2_err_pct', 'RM3_Nmm', 'RM3_hand', 'RM3_err_pct',
           'U1_top_mm', 'U1_beam_hand', 'U1_diff_pct', 'U2_top_mm', 'S_mises_max_MPa', 'z_S_max_m',
           'wall_time_s', 'status']
LBA_COLS = ['mesh_factor', 'n_shell_elements', 'N_circ', 'mode', 'eigenvalue', 'change_vs_finest_pct',
            'z_max_radial_buckle_m', 'section', 'wall_time_s', 'status']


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
    log('IEA 15 MW tower - LA and LBA with mesh study  (script version 3: LBA with search range + subspace fallback)')
    log('Tower base z = %.1f m, height %.0f mm, %d sections' % (Z_BASE / 1000.0, H, len(SECTIONS)))
    log('Loads at top: F = %.4g N, M = %.4g Nmm, V = %.4g N (+ self-weight)'
        % (LOADS['F_top_N'], LOADS['M_top_Nmm'], LOADS['V_top_N']))
    log('Hand checks: mass %.1f t, base RM3 %.4g Nmm, base RF2 %.4g N, beam top deflection %.1f mm,'
        ' rough LBA %.3f at z = %.1f m'
        % (HAND['mass_t'], HAND['RM3'], HAND['RF2'], HAND['U1'], HAND['lba_hand'],
           (HAND['lba_hand_y'] + Z_BASE) / 1000.0))
    for mf in MESH_FACTORS:
        nc, nmer = mesh_numbers(mf)
        log('  mesh factor %.2f: N = %d around, %d along -> %d elements'
            % (mf, nc, pysum(list(nmer.values())), nc * pysum(list(nmer.values()))))

    la_rows, lba_rows = [], []
    for mf in MESH_FACTORS:
        tag = 'm%03d' % int(round(mf * 100))
        if RUN_LA:
            row = {'mesh_factor': mf, 'mass_hand_t': '%.2f' % HAND['mass_t'],
                   'mass_report_t': REF_MASS_REPORT_T}
            try:
                m, n_sh, n_c = build_model('LA_' + tag, mf)
                row.update({'n_shell_elements': n_sh, 'N_circ': n_c})
                m.StaticStep(name='LA', previous='Initial', nlgeom=OFF)
                m.fieldOutputRequests['F-Output-1'].setValues(variables=('S', 'U', 'UR', 'RF', 'RM'))
                add_loads(m, 'LA')
                log('LA  %s: %d shell elements (N = %d)' % (tag, n_sh, n_c))
                ok, wall = run_job('LA_' + tag, 'LA_' + tag)
                del mdb.models['LA_' + tag]
                row['wall_time_s'] = '%.0f' % wall
                row['mass_t'] = '%.2f' % mass_from_dat('LA_' + tag)
                if ok:
                    r = extract_la('LA_' + tag)
                    row.update({
                        'RF1_N': fmt(r['RF1'], 6), 'RF1_hand': fmt(HAND['RF1'], 6),
                        'RF2_N': fmt(r['RF2'], 6), 'RF2_hand': fmt(HAND['RF2'], 6),
                        'RF2_err_pct': pct(r['RF2'], HAND['RF2']),
                        'RM3_Nmm': fmt(r['RM3'], 6), 'RM3_hand': fmt(HAND['RM3'], 6),
                        'RM3_err_pct': pct(r['RM3'], HAND['RM3']),
                        'U1_top_mm': '%.1f' % r['U1'], 'U1_beam_hand': '%.1f' % HAND['U1'],
                        'U1_diff_pct': pct(r['U1'], HAND['U1']), 'U2_top_mm': '%.2f' % r['U2'],
                        'S_mises_max_MPa': '%.1f' % r['S_max'],
                        'z_S_max_m': '%.2f' % ((r['y_S_max'] + Z_BASE) / 1000.0), 'status': 'OK'})
                    log('    top U1 = %.1f mm (beam %.1f), base RM3 = %.5g (hand %.5g), RF2 = %.5g (hand %.5g),'
                        ' max Mises %.0f MPa at z = %.1f m, mass %s t'
                        % (r['U1'], HAND['U1'], r['RM3'], HAND['RM3'], r['RF2'], HAND['RF2'],
                           r['S_max'], (r['y_S_max'] + Z_BASE) / 1000.0, row['mass_t']))
                else:
                    row['status'] = 'FAILED (see .msg/.dat)'
                    log('    LA job failed')
            except Exception as exc:
                row['status'] = 'ERROR: %s' % str(exc).replace(',', ';')
                log('    LA ERROR: %s' % exc)
            la_rows.append(row)
            write_csv('la_results.csv', LA_COLS, la_rows)

        if RUN_LBA:
            try:
                modes, n_sh, n_c, wall, solver = [], 0, 0, 0.0, ''
                for solver in ('LANCZOS', 'SUBSPACE'):
                    job = LBA_JOB_PREFIX + tag + ('' if solver == 'LANCZOS' else '_sub')
                    m, n_sh, n_c = build_model(job, mf)
                    if solver == 'LANCZOS':
                        # a search range helps Lanczos find its first shift (without it: "no eigenvalues")
                        m.BuckleStep(name='LBA', previous='Initial', numEigen=NUM_EIGEN, eigensolver=LANCZOS,
                                     minEigen=0.0, maxEigen=LBA_MAX_EIGEN)
                    else:
                        m.BuckleStep(name='LBA', previous='Initial', numEigen=NUM_EIGEN, eigensolver=SUBSPACE,
                                     vectors=2 * NUM_EIGEN, maxIterations=300)
                    m.fieldOutputRequests['F-Output-1'].setValues(variables=('U',))
                    add_loads(m, 'LBA')
                    log('LBA %s (%s): %d shell elements (N = %d)' % (tag, solver, n_sh, n_c))
                    ok, wall = run_job(job, job)
                    del mdb.models[job]
                    if os.path.exists(job + '.odb'):
                        modes = extract_lba(job)
                    if modes:
                        break
                    log('    %s found no eigenvalues%s' % (solver, ' - trying SUBSPACE' if solver == 'LANCZOS' else ''))
                if modes:
                    for (k, ev, yb, sec) in modes:
                        lba_rows.append({'mesh_factor': mf, 'n_shell_elements': n_sh, 'N_circ': n_c,
                                         'mode': k, 'eigenvalue': '%.4f' % ev,
                                         'z_max_radial_buckle_m': '%.2f' % ((yb + Z_BASE) / 1000.0),
                                         'section': sec, 'wall_time_s': '%.0f' % wall,
                                         'status': 'OK (%s)' % solver})
                    log('    mode 1: R_cr = %.4f (rough hand %.3f), largest buckle at z = %.1f m in %s  [%s]'
                        % (modes[0][1], HAND['lba_hand'], (modes[0][2] + Z_BASE) / 1000.0, modes[0][3], solver))
                else:
                    lba_rows.append({'mesh_factor': mf, 'status': 'NO EIGENVALUES (both solvers)'})
                    log('    no eigenvalues found with either solver')
            except Exception as exc:
                lba_rows.append({'mesh_factor': mf, 'status': 'ERROR: %s' % str(exc).replace(',', ';')})
                log('    LBA ERROR: %s' % exc)
            # mesh convergence: change of each mode relative to the finest mesh done so far
            ok_rows = [r for r in lba_rows if str(r.get('status', '')).startswith('OK')]
            if ok_rows:
                finest = max([r['mesh_factor'] for r in ok_rows])
                ref = {}
                for r in ok_rows:
                    if r['mesh_factor'] == finest:
                        ref[r['mode']] = float(r['eigenvalue'])
                for r in ok_rows:
                    if r['mode'] in ref:
                        r['change_vs_finest_pct'] = pct(float(r['eigenvalue']), ref[r['mode']])
            write_csv('lba_results.csv', LBA_COLS, lba_rows)

    # ---------------- summary ----------------
    with open('summary.txt', 'w') as f:
        f.write('IEA 15 MW reference tower - LA and LBA\n')
        f.write('Loads: F = %.4g N, M_top = %.4g Nmm, V = %.4g N, plus self-weight\n'
                % (LOADS['F_top_N'], LOADS['M_top_Nmm'], LOADS['V_top_N']))
        f.write('Hand: mass %.1f t (report %.0f t), base moment %.5g Nmm, base axial %.5g N, '
                'beam top deflection %.1f mm, rough LBA %.3f at z = %.1f m\n\n'
                % (HAND['mass_t'], REF_MASS_REPORT_T, HAND['RM3'], HAND['RF2'], HAND['U1'],
                   HAND['lba_hand'], (HAND['lba_hand_y'] + Z_BASE) / 1000.0))
        for r in la_rows:
            if r.get('status') == 'OK':
                f.write('LA  mesh %.2f (%s el.): top U1 %s mm (beam %s, %s %%), base RM3 %s (%s %%), '
                        'RF2 %s (%s %%), max Mises %s MPa at z = %s m, mass %s t\n'
                        % (r['mesh_factor'], r['n_shell_elements'], r['U1_top_mm'], r['U1_beam_hand'],
                           r['U1_diff_pct'], r['RM3_Nmm'], r['RM3_err_pct'], r['RF2_N'],
                           r['RF2_err_pct'], r['S_mises_max_MPa'], r['z_S_max_m'], r['mass_t']))
        f.write('\n')
        for r in lba_rows:
            if str(r.get('status', '')).startswith('OK') and r.get('mode') == 1:
                f.write('LBA mesh %.2f (%s el.): R_cr %s (%s %% vs finest), buckle at z = %s m in %s\n'
                        % (r['mesh_factor'], r['n_shell_elements'], r['eigenvalue'],
                           r.get('change_vs_finest_pct', ''), r['z_max_radial_buckle_m'], r['section']))
    log(open('summary.txt').read())
    log('Done. Results in %s' % os.getcwd())


main()
