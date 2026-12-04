# -*- coding: utf-8 -*-
"""
IEA 15 MW reference tower - STEP 4: natural frequencies (does the tower avoid the rotor speeds?).

Two models, same shell mesh as steps 1-3 (S4R, mesh factor from IEA_MESH, default 0.5 and 0.75 are run):
  TOWER    : tower only, fixed at the tower base (z = 15 m)                       -> job FREQ_TOWER_m050 ...
  MONOPILE : tower + monopile down to the seabed (z = -30 m), clamped at the seabed, transition piece 100 t at z = 15 m
             (same support as the OpenFAST SubDyn model of the monopile version)  -> job FREQ_MONO_m050 ...
Rotor-nacelle assembly (RNA) at the tower top: 1017 t (NREL/TP-5000-75698, Table 1-1) as a point mass, with ESTIMATED
rotary inertias (tilt 2.0e8, yaw 2.1e8, roll 1.26e7 kg m^2; see README). Water added mass and soil are not modelled.
Checks: (1) a beam model of the same tower (Euler-Bernoulli, numpy) written to the log;
        (2) the report: first tower-monopile frequency 0.170 Hz (NREL report, Section 4; with the foundation as designed);
        (3) rotor bands: 1P = 5.0-7.56 rpm -> 0.083-0.126 Hz, 3P -> 0.250-0.378 Hz.
HOW TO RUN: double-click run_step4_frequency.bat (Abaqus 2024, 2 cores). A few minutes per job.
Results: results_step4/frequencies.csv, summary_step4.txt, run_log.txt. UNITS: mm, N, tonne, s.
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
SUFFIX = ''


MESHES = [float(v) for v in os.environ.get('IEA_MESH', '0.5,0.75').split(',')]
MESHES_MONO = [float(v) for v in os.environ.get('IEA_MESH_MONO', '0.5,0.6').split(',')]   # 0.75 ran out of memory on the laptop
MODELS = [v.strip().upper() for v in os.environ.get('IEA_MODELS', 'TOWER,MONOPILE').split(',')]
NUM_CPUS = int(os.environ.get('IEA_CPUS', '2'))
WORK_DIR = 'results_step4'
REUSE_FINISHED_JOBS = True
N_MODES = 12
TOWER_CSV = os.path.join('data', 'iea15mw_tower_geometry.csv')
MONO_CSV = os.path.join('data', 'iea15mw_monopile_geometry.csv')
RNA_MASS_T = 1017.0                       # t
RNA_I_KGM2 = (1.26e7, 2.1e8, 2.0e8)       # roll (about x), yaw (about y), tilt (about z) - ESTIMATES, see README
TP_MASS_T = 100.0                         # transition piece, at z = 15 m (monopile model only)
F_REPORT = 0.170                          # Hz, first tower-monopile frequency, NREL/TP-5000-75698 Section 4
RPM_MIN, RPM_MAX = 5.0, 7.56
C_MERID = 0.172
C_CIRC = 0.344
E_MOD = 200000.0          # MPa
NU = 0.3
RHO_STEEL = 7800.0        # kg/m^3
OUTFITTING = 1.07         # +7 % for flanges, platforms, welds (report)
RHO = RHO_STEEL * OUTFITTING * 1.0e-12   # tonne/mm^3
GRAV = 9810.0             # mm/s^2
REF_MASS_REPORT_T = 860.0 # NREL report Table 1-1 (2020 geometry)

# ---- Mesh rule from the 8-MW benchmark paper mesh --------------------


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


SECTIONS = []
Z_BASE = 0.0
H = 0.0
SEC_Y = {}
MER_PTS = []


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




def set_geometry(kind):
    global SECTIONS, Z_BASE, H, SEC_Y, MER_PTS
    if kind == 'MONOPILE':
        tmp = 'combined_geometry.csv'
        with open(tmp, 'w') as f:
            for p in (MONO_CSV, TOWER_CSV):
                rows = [l for l in open(os.path.join('..', p)) if l.strip() and not l.startswith('#')
                        and not l.lower().startswith('z')]
                if p == TOWER_CSV:
                    rows = rows[1:]       # first tower row (z = 15 m) coincides with the monopile top
                    rows.insert(0, rows[0].replace(rows[0].split(',')[0], '15.000', 1))
                f.writelines(rows)
        SECTIONS = read_geometry(tmp)
    else:
        SECTIONS = read_geometry(os.path.join('..', TOWER_CSV))
    Z_BASE = SECTIONS[0][1]
    H = SECTIONS[-1][2] - Z_BASE
    SEC_Y = {}
    for (nm, z0, z1, d0, d1, t) in SECTIONS:
        SEC_Y[nm] = (z0 - Z_BASE, z1 - Z_BASE)
    MER_PTS = mid_radius_points()

def log(msg):
    print(msg)
    with open('run_log%s.txt' % SUFFIX, 'a') as f:
        f.write(msg + '\n')


def fmt(x, n=4):
    return ('%.' + str(n) + 'g') % x


def pct(a, b):
    if b == 0:
        return ''
    return '%.3f' % (100.0 * (a - b) / abs(b))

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


def job_done(job_name):
    return os.path.exists(job_name + '.odb') and os.path.exists(job_name + '.sta') \
        and not os.path.exists(job_name + '.lck')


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
    return job_done(job_name), time.time() - t0



def beam_check(kind):
    """Euler-Bernoulli beam model of the same structure (independent of the shell model)."""
    try:
        import numpy as np
    except Exception as exc:
        log('    (beam check skipped: %s)' % exc)
        return None
    segs = []
    for (nm, z0, z1, d0, d1, t) in SECTIONS:
        n = max(2, int((z1 - z0) / 1000.0))
        for k in range(n):
            a = z0 + (z1 - z0) * k / n
            b = z0 + (z1 - z0) * (k + 1) / n
            ym = (a + b) / 2.0 - Z_BASE
            r, tt = geom_at(ym)
            segs.append((b - a, math.pi * r ** 3 * tt, RHO * 2.0 * math.pi * r * tt))
    nn = len(segs) + 1
    K = np.zeros((2 * nn, 2 * nn))
    M = np.zeros((2 * nn, 2 * nn))
    ytop = [0.0]
    for e, (L, I, mu) in enumerate(segs):
        ytop.append(ytop[-1] + L)
        k = E_MOD * I / L ** 3 * np.array([[12, 6 * L, -12, 6 * L], [6 * L, 4 * L * L, -6 * L, 2 * L * L],
                                           [-12, -6 * L, 12, -6 * L], [6 * L, 2 * L * L, -6 * L, 4 * L * L]])
        mm = mu * L / 420.0 * np.array([[156, 22 * L, 54, -13 * L], [22 * L, 4 * L * L, 13 * L, -3 * L * L],
                                        [54, 13 * L, 156, -22 * L], [-13 * L, -3 * L * L, -22 * L, 4 * L * L]])
        ix = [2 * e, 2 * e + 1, 2 * e + 2, 2 * e + 3]
        K[np.ix_(ix, ix)] += k
        M[np.ix_(ix, ix)] += mm
    M[-2, -2] += RNA_MASS_T
    M[-1, -1] += RNA_I_KGM2[2] * 1.0e3        # kg m^2 -> t mm^2
    if kind == 'MONOPILE':
        j = int(np.argmin(np.abs(np.array(ytop) - (15000.0 - Z_BASE))))
        M[2 * j, 2 * j] += TP_MASS_T
    K, M = K[2:, 2:], M[2:, 2:]
    ev = np.sort(np.real(np.linalg.eigvals(np.linalg.solve(M, K))))
    f = [math.sqrt(v) / (2.0 * math.pi) for v in ev[:3]]
    log('    beam model (%d elements): f1 = %.4f Hz, f2 = %.4f Hz' % (len(segs), f[0], f[1]))
    return f


COLS = ['model', 'mesh', 'job', 'mode', 'freq_Hz', 'kind', 'tip_U1', 'tip_U3', 'note']


def add_masses(m, kind):
    a = m.rootAssembly
    i1, i2, i3 = [v * 1.0e3 for v in RNA_I_KGM2]           # kg m^2 -> t mm^2
    a.engineeringFeatures.PointMassInertia(name='RNA', region=a.sets['TIP'], mass=RNA_MASS_T,
                                           i11=i1, i22=i2, i33=i3, alpha=0.0, composite=0.0)
    if kind == 'MONOPILE':
        big = 8000.0
        yj = 15000.0 - Z_BASE
        it = a.instances['TOWER-1']
        edges = it.edges.getByBoundingBox(xMin=-big, xMax=big, yMin=yj - 1.0, yMax=yj + 1.0, zMin=-big, zMax=big)
        a.Surface(name='TP_RING', side1Edges=edges)
        rp = a.ReferencePoint(point=(0.0, yj, 0.0))
        a.Set(name='TP_RP', referencePoints=(a.referencePoints[rp.id],))
        m.Coupling(name='TP_COUPLING', controlPoint=a.sets['TP_RP'], surface=a.surfaces['TP_RING'],
                   influenceRadius=WHOLE_SURFACE, couplingType=DISTRIBUTING, weightingMethod=UNIFORM,
                   u1=ON, u2=ON, u3=ON, ur1=ON, ur2=ON, ur3=ON)
        a.engineeringFeatures.PointMassInertia(name='TP', region=a.sets['TP_RP'], mass=TP_MASS_T,
                                               alpha=0.0, composite=0.0)


def read_modes(job):
    out = []
    odb = session.openOdb(name=job + '.odb', readOnly=True)
    try:
        st = odb.steps['FREQ']
        tip = odb.rootAssembly.nodeSets['TIP']
        for kf in range(1, len(st.frames)):
            fr = st.frames[kf]
            u = fr.fieldOutputs['U']
            ut = u.getSubset(region=tip).values[0].data
            umax = max([math.sqrt(v.data[0] ** 2 + v.data[1] ** 2 + v.data[2] ** 2) for v in u.values])
            tipn = math.sqrt(ut[0] ** 2 + ut[1] ** 2 + ut[2] ** 2)
            share = tipn / umax if umax > 0 else 0.0
            if share > 0.5:
                kind = 'global bending, ' + ('fore-aft (x)' if abs(ut[0]) > abs(ut[2]) else 'side-side (z)')
            elif share > 0.05:
                kind = 'global (higher) / mixed'
            else:
                kind = 'local shell (ovalling)'
            out.append((fr.mode, fr.frequency, kind, ut[0] / umax if umax else 0.0, ut[2] / umax if umax else 0.0))
    finally:
        odb.close()
    return out


def main():
    if not os.path.exists(WORK_DIR):
        os.makedirs(WORK_DIR)
    os.chdir(WORK_DIR)
    if os.path.exists('run_log.txt'):
        os.remove('run_log.txt')
    f1p = (RPM_MIN / 60.0, RPM_MAX / 60.0)
    f3p = (3 * RPM_MIN / 60.0, 3 * RPM_MAX / 60.0)
    log('IEA 15 MW - STEP 4: natural frequencies. Models %s, meshes %s, %d cores' % (MODELS, MESHES, NUM_CPUS))
    log('Rotor bands: 1P %.3f-%.3f Hz, 3P %.3f-%.3f Hz; report: first tower-monopile mode %.3f Hz'
        % (f1p[0], f1p[1], f3p[0], f3p[1], F_REPORT))
    rows = []
    for kind in MODELS:
        set_geometry(kind)
        log('%s model: %d sections, base at z = %.1f m, height %.1f m' % (kind, len(SECTIONS), Z_BASE / 1000.0, H / 1000.0))
        fb = beam_check(kind)
        for mf in (MESHES_MONO if kind == 'MONOPILE' else MESHES):
            job = 'FREQ_%s_m%03d' % ('TOWER' if kind == 'TOWER' else 'MONO', int(round(mf * 100)))
            try:
                m, n_sh, n_c = build_model(job, mf)
                m.FrequencyStep(name='FREQ', previous='Initial', numEigen=N_MODES, eigensolver=LANCZOS)
                m.fieldOutputRequests['F-Output-1'].setValues(variables=('U',))
                add_masses(m, kind)
                log('%s: %d shell elements' % (job, n_sh))
                ok, wall = run_job(job, job)
                del mdb.models[job]
                if not os.path.exists(job + '.odb'):
                    log('    job failed (see .dat/.msg)')
                    continue
                modes = read_modes(job)
                for (k, f, what, u1, u3) in modes:
                    band = ('in 1P band!' if f1p[0] <= f <= f1p[1] else ('in 3P band!' if f3p[0] <= f <= f3p[1] else ''))
                    log('    mode %2d: %.4f Hz  %s %s' % (k, f, what, band))
                    rows.append({'model': kind, 'mesh': mf, 'job': job, 'mode': k, 'freq_Hz': '%.4f' % f,
                                 'kind': what, 'tip_U1': '%.3f' % u1, 'tip_U3': '%.3f' % u3, 'note': band})
                glob = [x for x in modes if x[2].startswith('global bending')]
                if glob:
                    f1 = glob[0][1]
                    msg = '    first global bending: %.4f Hz' % f1
                    if fb:
                        msg += ' (beam model %.4f Hz, %s %%)' % (fb[0], pct(f1, fb[0]))
                    if kind == 'MONOPILE':
                        msg += ', report %.3f Hz (%s %%)' % (F_REPORT, pct(f1, F_REPORT))
                    msg += ', margin to 1P max %.0f %%, to 3P min %.0f %%' % (100 * (f1 / f1p[1] - 1), 100 * (1 - f1 / f3p[0]))
                    log(msg)
            except Exception as exc:
                log('    ERROR %s: %s' % (job, exc))
            with open('frequencies.csv', 'w') as f:
                f.write(','.join(COLS) + '\n')
                for r in rows:
                    f.write(','.join([str(r[c]) for c in COLS]) + '\n')
    with open('summary_step4.txt', 'w') as f:
        f.write(open('run_log.txt').read())
    log('Done. Results in %s' % os.getcwd())


main()
