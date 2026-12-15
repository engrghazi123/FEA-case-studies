# -*- coding: utf-8 -*-
"""
L22 (15 Dec 2026, laptop): FATIGUE of the tower door and the girth welds (DNV-RP-C203), stage IEA_STAGE=FAT.
  Same tower, door and frame as step 7 / L21. Linear static runs (nlgeom OFF), perfect shell, NO self-weight and
  NO rotor weight: only the bending load (thrust at the top + the spread wind, base moment 415 MNm). A fatigue check
  needs stress RANGES; in a linear model the stress range is (stress at this load) x (moment range / 415 MNm).
  Runs: NODOOR_FAT (nominal stress, girth welds), DOOR_FAT_fine / _fine4 (bare door, edge elements 20 / 10 mm),
        DOORFR_FAT_fine / _fine4 (door + frame, 20 / 10 mm), *_Z = wind turned by 90 deg (door on the side of the
        tower, at the neutral axis of the bending).
  Each run writes fat_door_<job>.csv (node-averaged shell stresses S11 = hoop, S22 = axial, S12, at both surfaces,
  around the door), fat_strip_<job>.csv (NODOOR only: nodes on the +x line over the full height, for the girth welds)
  and fat_reaction_<job>.txt (base reactions = equilibrium check). The fatigue check itself (hot-spot method A,
  S-N curves, SCF of the girth welds) is done afterwards from these tables by post_L22_fatigue.py (plain Python).
(The step 7 description follows.)
IEA 15 MW reference tower - STEP 7: DOOR OPENING near the base (with and without a door frame), on top of the
  step 6 model (weld depressions at every girth weld, class A or C, spread wind load DIST).
  DOOR (ASSUMED - the IEA reference design has no door): stadium shape (straight sides + half-circles top and bottom),
       width DOOR_W = 1300 mm, height DOOR_H = 2600 mm, centre DOOR_YC = 3500 mm above the tower base, on the +x side
       (the leeward side = the side in COMPRESSION under the +x wind) - the worst position.
  FRAME (ASSUMED): a flat steel ring around the opening, standing radially (DOOR_FR_DEPTH x DOOR_FR_T = 300 x 80 mm),
       centred on the wall, modelled as B31 beams ('stringers') on the edge of the hole. Size rule (assumed): the two
       vertical sides replace the steel cut out by the door: 2 x 300 x 80 = 48 000 mm2 vs 1300 x 39.5 = 51 350 mm2.
  Mesh: as step 6 (mesh 0.75), but section S01 is meshed free with DOOR_H_EL = 40 mm elements on the door edge.
  Reference without a door: GMNIA_W_ALL_A_DIST = 1.6704, GMNIA_W_ALL_C_DIST = 1.3586 (results_step6).
  Stage: IEA_STAGE=GEOM builds and meshes only (+ a mesh picture); RUN (default) also runs.  Results: results_step7.
(The step 6 description follows.)
IEA 15 MW reference tower - STEP 6: WELD DEPRESSIONS as the dent shape (same model, loads and method as step 3).
  Why: Marc Seidel (Siemens Gamesa, 1 Dec 2026) - IEC 61400-6 Ed. 2 will allow weld depressions as the governing
  imperfection for undisturbed shells; the EN 1993-1-6 reduction curves (Annexes D, E) are based on them.
  Shape (Rotter & Teng 1989, axisymmetric, inward, 'type A', k = 1), at a circumferential (girth) weld at height z_w:
      w(x) = -d0 * exp(-pi|x|/lam) * (cos(pi|x|/lam) + sin(pi|x|/lam)),   x = z - z_w,
      lam  = pi * sqrt(r t) / (3 (1 - nu^2))^0.25      (r, t of the plate on that side of the weld)
  Size: the SAME rule as the buckling-mode dents of steps 2/3 - a straight gauge l_gx = 4 sqrt(r t) (thinner plate)
  must measure the tolerance depth U0 * l_gx (U0 = 0.006 / 0.010 / 0.016 for class A / B / C).
  W_ALL  = a depression at every girth weld;  W_CRIT = only at the weld where the buckle formed in step 2/3
           (119 m for the harsh load, 106 m for the spread wind).
  Results: results_step6.
(The step 3 description follows.)
STEP 3: checks of the step 2 results (same method and code as step 2).
  Part MESH: GMNA and GMNIA (mode 1, +A) on the finer mesh 1.0 (dent from results_step1/LBA2_m100_sub.odb).
  Part DIST: a second load shape with the SAME base moment (415 MNm): thrust at the top, NO top moment, and the rest
             as wind spread over the tower height. LBA_DIST gives the buckling shape for this load, then GMNA_DIST and
             GMNIA_M1_pA_DIST (dent calibrated from LBA_DIST mode 1).
  Part SIGN: GMNIA mode 1 with the dent flipped (-) for classes B and C (step 2 had only + for B and C).
Choose the part with the environment variables IEA_RUNS, IEA_MESH (0.75 or 1.0), IEA_LOAD (POINT or DIST), IEA_CPUS, IEA_PART.
Results go to results_step3.

(Original step 2 description:)
Same verified method as the 8-MW benchmark Step 2 (all load factors within 0.35 % of Sadowski & Seidel 2023).

WHAT THE SCRIPT DOES
  1. Reads the dent shapes from the Step 1 buckling result (results_step1/LBA2_m075_sub.odb, mesh 0.75):
     mode 1 (largest buckle in section S09, z = 120 m) and the first mode whose buckle lies in S08 (z = 106 m).
  2. Calibrates the dent size for each shape like the paper (calibrate_dent.py): meridional gauge
     l_gx = 4*sqrt(r*t) at the buckle, tolerance delta_0 = U0*l_gx (U0 = 0.006 / 0.010 / 0.016 for classes
     A / B / C), gauge depth of the mode -> c_delta -> dent amplitude SF = s * delta_0 * c_delta.
  3. Runs (arc-length / Riks, ideal elastic-plastic steel, f_y = 345 MPa, all loads incl. self-weight scaled together):
       GMNA (perfect), GMNIA mode 1 +A, -A, +B, +C, GMNIA S08 mode +A, MNA (plastic collapse).
  4. Writes results_step2/nonlinear_results.csv, dent_calibration.txt, summary_step2.txt and the
     load-deflection history of every run (curve_<job>.csv).

DESIGN CHECK (simplified, as in the 8-MW paper Section 10.4, with k_GMNIA = 1):
  the load case is characteristic, so the tower passes if  R_GMNIA >= gamma_F * gamma_M1 = 1.35 * 1.1 = 1.485.

HOW TO RUN: double-click run_step2_nonlinear.bat (Abaqus 2024). Needs results_step1 (from Step 1) and
            calibrate_dent.py in this folder.  Each Riks run takes a few hours on 2 cores.
UNITS: mm, N, MPa, tonne, s.   y = tower axis, y = 0 at the tower base (z = 15 m).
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
import sys
sys.path.insert(0, os.getcwd())
import calibrate_dent as cal

# =====================================================================
# USER SETTINGS
# =====================================================================
MESH_FACTOR = float(os.environ.get('IEA_MESH', '0.75'))   # 0.75 (step 2) or 1.0 (mesh check)
STEP1_DIR = 'results_step1'
STEP1_LBA = ['LBA2_m%03d_sub.odb' % int(round(MESH_FACTOR * 100)), 'LBA2_m%03d.odb' % int(round(MESH_FACTOR * 100))]
LOAD_MODE = os.environ.get('IEA_LOAD', 'DIST').strip().upper()
STAGE = os.environ.get('IEA_STAGE', 'RUN').strip().upper()
# L21 (14 Dec 2026): GEOM_LA = build + mesh the LA (linear) models only, no run (TEST)
LA_MODE = STAGE in ('LA', 'GEOM_LA')
FAT_MODE = STAGE in ('FAT', 'GEOM_FAT')     # L22: fatigue load (bending only), stress tables for the fatigue check
if STAGE in ('GEOM_LA', 'GEOM_FAT'):
    STAGE = 'GEOM'
CUR_WIND = 'X'                               # L22: wind direction of the current run (X = door on the compressed side)
FAT_PAD = 400.0                              # mm, stress table window around the door: door size + 400 mm each side
STRIP_Z = 120.0                              # mm, |z| < this on the +x side = the line used for the girth welds
DOOR_W, DOOR_H, DOOR_YC = 1300.0, 2600.0, 3500.0      # mm (assumed)
DOOR_FR_DEPTH, DOOR_FR_T = 300.0, 80.0                 # mm, radial depth x thickness of the frame (assumed)
DOOR_H_EL = 40.0                                       # mm, element size on the door edge   # POINT = step 2 load, DIST = spread wind
M_BASE_TARGET = 415.0e9      # Nmm, base moment of the load case (same for both load shapes)
NUM_CPUS = 2
WORK_DIR = os.environ.get('IEA_WORK', 'results_step7')
REUSE_FINISHED_JOBS = True
FY = 345.0                     # MPa, ideal elastic - perfectly plastic (as in the 8-MW benchmark)
MAX_INC_GMN = 150              # Riks increments for GMNA / GMNIA (the peak is usually reached within 20-80)
MAX_LPF = 4.0
GAMMA_F, GAMMA_M1 = 1.35, 1.1
GEOM_CSV = os.path.join('data', 'iea15mw_tower_geometry.csv')
LOAD_CSV = os.path.join('data', 'iea15mw_load_case.csv')
# (job name, analysis, dent sign, quality class, dent shape)   - run in this order; finished runs are reused
RUNS = [                                            # all with IEA_LOAD=DIST (spread wind), weld depressions W_ALL
    ('DOOR_W_ALL_A_DIST',   'GMNIA', +1, 'A', 'W_ALL'),     # door, no frame
    ('DOORFR_W_ALL_A_DIST', 'GMNIA', +1, 'A', 'W_ALL'),     # door + frame
    ('DOOR_W_ALL_C_DIST',   'GMNIA', +1, 'C', 'W_ALL'),
    ('DOORFR_W_ALL_C_DIST', 'GMNIA', +1, 'C', 'W_ALL'),
    ('DOOR_W_ALL_A_DIST_fine', 'GMNIA', +1, 'A', 'W_ALL'),  # MESH CHECK: section S01 elements half as big (door edge 20 mm)
]
if LA_MODE:      # L6 (laptop): LINEAR stress around the door, perfect tower, characteristic load (LPF = 1)
    RUNS = [('NODOOR_LA', 'LA', 0, '-', ''), ('DOOR_LA', 'LA', 0, '-', ''), ('DOORFR_LA', 'LA', 0, '-', ''),
            ('DOOR_LA_fine', 'LA', 0, '-', ''),
            ('DOOR_LA_fine4', 'LA', 0, '-', ''),      # L21: door edge 10 mm (4 x finer than 40 mm)
            ('DOORFR_LA_fine', 'LA', 0, '-', '')]     # L21: frame with the door edge 20 mm
if FAT_MODE:     # L22 (laptop): fatigue load, linear, stress tables
    RUNS = [('NODOOR_FAT', 'FAT', 0, '-', ''),
            ('DOOR_FAT_fine', 'FAT', 0, '-', ''),        # bare door, door edge 20 mm
            ('DOOR_FAT_fine4', 'FAT', 0, '-', ''),       # bare door, door edge 10 mm
            ('DOORFR_FAT_fine', 'FAT', 0, '-', ''),      # door + frame, 20 mm
            ('DOORFR_FAT_fine4', 'FAT', 0, '-', ''),     # door + frame, 10 mm (new mesh, first time with the frame)
            ('DOOR_FAT_fine4_Z', 'FAT', 0, '-', ''),     # wind turned 90 deg: door at the neutral axis
            ('DOORFR_FAT_fine4_Z', 'FAT', 0, '-', '')]
# ---- Parallel runs: a .bat file can choose a part of RUNS, the cores and a name for its own files ----
#   IEA_RUNS = comma-separated job names (empty = all), IEA_CPUS = cores per job, IEA_PART = file-name tag
_sel = [x.strip() for x in os.environ.get('IEA_RUNS', '').split(',') if x.strip()]
if _sel:
    RUNS = [r for r in RUNS if r[0] in _sel]
NUM_CPUS = int(os.environ.get('IEA_CPUS', NUM_CPUS))
PART = os.environ.get('IEA_PART', '').strip()
SUFFIX = ('_' + PART) if PART else ''
# =====================================================================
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


def wind_traction():
    """Uniform traction t (MPa) in +x on the whole shell so that its moment about the base equals
    M_BASE_TARGET - F_top * H (force per height = t * 2 pi r(y), so wider parts get more wind)."""
    n = 4000
    dy = H / n
    integ = 0.0
    total = 0.0
    for i in range(n):
        y = (i + 0.5) * dy
        r, t = geom_at(y)
        integ += 2.0 * math.pi * r * y * dy
        total += 2.0 * math.pi * r * dy
    m_dist = M_BASE_TARGET - LOADS['F_top_N'] * H
    tr = m_dist / integ
    return tr, tr * total, m_dist


TRACTION, Q_DIST, M_DIST = wind_traction() if LOAD_MODE == 'DIST' else (0.0, 0.0, 0.0)
H_REF = LOADS['F_top_N'] + Q_DIST       # total horizontal load at LPF = 1 (base shear)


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


def add_door(m, p):
    """Cut the stadium-shaped door through the +x wall of section S01; return the edges of the hole.
    The sketch orientation on the datum plane is not obvious, so the cut is tried with the possible orientations and
    kept only when the hole edges are found at the right place (+x side, around y = DOOR_YC); otherwise the trial
    feature is deleted again (test 1 on 1 Dec: the first trial cut nothing on the +x side)."""
    r_out = SECTIONS[0][3] / 2.0
    dpl = p.DatumPlaneByPrincipalPlane(principalPlane=YZPLANE, offset=r_out + 500.0)   # plane outside the wall
    dax = p.DatumAxisByPrincipalAxis(principalAxis=YAXIS)
    hs = DOOR_H / 2.0 - DOOR_W / 2.0               # half-length of the straight sides
    w2 = DOOR_W / 2.0

    def on_door(pt):
        return pt[0] > 0.0 and abs(pt[1] - DOOR_YC) < DOOR_H / 2.0 + 5.0 and abs(pt[2]) < DOOR_W / 2.0 + 5.0

    def door_edges():
        return [e for e in p.edges if on_door(e.pointOn[0])
                and all(on_door(p.vertices[v].pointOn[0]) for v in e.getVertices())]   # not the seam line

    trial = 0
    for orient in (RIGHT, TOP, LEFT, BOTTOM):
        for swap in (False, True):
            for flip in (OFF, ON):
                trial += 1
                n_feat = len(p.features.keys())
                keys0 = set(p.features.keys())
                try:
                    tr = p.MakeSketchTransform(sketchPlane=p.datums[dpl.id], sketchUpEdge=p.datums[dax.id],
                                               sketchPlaneSide=SIDE1, sketchOrientation=orient,
                                               origin=(r_out + 500.0, 0.0, 0.0))
                    sk = m.ConstrainedSketch(name='door%d' % trial, sheetSize=20000.0, transform=tr)
                    P = (lambda u, v: (v, u)) if swap else (lambda u, v: (u, v))   # (horizontal, vertical)
                    for sg in (-1.0, 1.0):
                        sk.Line(point1=P(sg * w2, DOOR_YC - hs), point2=P(sg * w2, DOOR_YC + hs))
                    sk.ArcByCenterEnds(center=P(0.0, DOOR_YC + hs), point1=P(w2, DOOR_YC + hs),
                                       point2=P(-w2, DOOR_YC + hs), direction=COUNTERCLOCKWISE if not swap else CLOCKWISE)
                    sk.ArcByCenterEnds(center=P(0.0, DOOR_YC - hs), point1=P(-w2, DOOR_YC - hs),
                                       point2=P(w2, DOOR_YC - hs), direction=COUNTERCLOCKWISE if not swap else CLOCKWISE)
                    p.CutExtrude(sketchPlane=p.datums[dpl.id], sketchUpEdge=p.datums[dax.id], sketchPlaneSide=SIDE1,
                                 sketchOrientation=orient, sketch=sk, depth=1500.0, flipExtrudeDirection=flip)
                except Exception as exc:
                    log('    door trial %d (%s, swap %s, flip %s): no cut (%s)' % (trial, orient, swap, flip,
                                                                                str(exc).split('\n')[0][:80]))
                    added = [k for k in p.features.keys() if k not in keys0]
                    if added:
                        p.deleteFeatures(tuple(added))
                    continue
                edges = door_edges()
                if edges:
                    log('    door %.0f x %.0f mm (stadium) cut at y = %.0f mm on the +x (compression) side: %d edge(s) '
                        '(trial %d: %s, swap %s, flip %s)' % (DOOR_W, DOOR_H, DOOR_YC, len(edges), trial, orient, swap, flip))
                    return edges
                # wrong place: report where the new edges are, then undo
                cand = [e.pointOn[0] for e in p.edges if len(e.getVertices()) != 1 and e.pointOn[0][1] < 20000.0]
                log('    door trial %d (%s, swap %s, flip %s): cut, but not at the door place (%d short edges below '
                    'y = 20 m, e.g. %s) - undone' % (trial, orient, swap, flip, len(cand),
                                                    ', '.join('(%.0f, %.0f, %.0f)' % c for c in cand[:3])))
                added = [k for k in p.features.keys() if k not in keys0]
                if added:
                    p.deleteFeatures(tuple(added))
    raise RuntimeError('door could not be cut at the right place (see the trials above)')


def add_frame(m, p, door_edges):
    """Radial flat-bar frame around the opening: B31 beams on the hole edge (stringers)."""
    seq = p.edges.findAt(*[(e.pointOn[0],) for e in door_edges])
    p.Stringer(edges=seq, name='DOOR_FRAME')
    p.Set(name='FRAME', stringerEdges=(('DOOR_FRAME', seq),))
    m.RectangularProfile(name='FRAME_PROFILE', a=DOOR_FR_DEPTH, b=DOOR_FR_T)
    m.BeamSection(name='FRAME_SEC', integration=DURING_ANALYSIS, poissonRatio=NU, profile='FRAME_PROFILE',
                  material='STEEL', temperatureVar=LINEAR, consistentMassMatrix=False)
    p.SectionAssignment(region=p.sets['FRAME'], sectionName='FRAME_SEC', offsetType=MIDDLE_SURFACE)
    p.assignBeamSectionOrientation(region=p.sets['FRAME'], method=N1_COSINES, n1=(1.0, 0.0, 0.0))
    p.setElementType(regions=p.sets['FRAME'], elemTypes=(mesh.ElemType(elemCode=B31, elemLibrary=STANDARD),))
    log('    door frame: radial flat bar %.0f x %.0f mm (B31 stringers), area %.0f mm2 per side'
        % (DOOR_FR_DEPTH, DOOR_FR_T, DOOR_FR_DEPTH * DOOR_FR_T))


LA_WIN = (DOOR_H, 1.5 * DOOR_W)     # read-out window around the door: |y - DOOR_YC| < 2600, |z| < 1950 mm, x > 0


def la_run(m, tag):
    """L6: linear static run (elastic, perfect shell, characteristic load) and the stress around the door.
    Mises stress at the shell surfaces (section points of the 5-point Simpson rule: top and bottom), largest value in
    the window around the door; for NODOOR_LA the AVERAGE in the same window = nominal stress (no door)."""
    m.StaticStep(name='LA', previous='Initial', nlgeom=OFF)
    m.fieldOutputRequests['F-Output-1'].setValues(variables=('S', 'U', 'RF'))
    add_loads(m, 'LA')
    ok, wall = run_job(tag, tag)
    del mdb.models[tag]
    out = {'analysis': 'LA', 'wall_time_s': '%.0f' % wall, 'status': 'OK' if ok else 'FAILED'}
    if not ok and not os.path.exists(tag + '.odb'):
        log('%s: linear run FAILED' % tag)
        return out
    odb = session.openOdb(name=tag + '.odb', readOnly=True)
    try:
        inst = odb.rootAssembly.instances['TOWER-1']
        xyz = dict((n.label, n.coordinates) for n in inst.nodes)
        fr = odb.steps['LA'].frames[-1]
        mis = fr.fieldOutputs['S'].getSubset(position=ELEMENT_NODAL).getScalarField(invariant=MISES)
        s22 = fr.fieldOutputs['S'].getSubset(position=ELEMENT_NODAL)
        vals, where = [], None
        smax = 0.0
        for v in mis.values:
            c = xyz.get(v.nodeLabel)
            if c is None or c[0] <= 0.0 or abs(c[1] - DOOR_YC) > LA_WIN[0] or abs(c[2]) > LA_WIN[1]:
                continue
            vals.append(v.data)
            if v.data > smax:
                smax, where = v.data, c
    finally:
        odb.close()
    if not vals:
        log('%s: no stresses found in the door window' % tag)
        return out
    mean = pysum(vals) / len(vals)
    LA_RES[tag] = (smax, mean, where)
    log('%s: linear run OK (%.0f s). Door window: Mises max %.1f MPa at (x %.0f, y %.0f, z %.0f) mm, mean %.1f MPa'
        % (tag, wall, smax, where[0], where[1], where[2], mean))
    if 'NODOOR_LA' in LA_RES and tag != 'NODOOR_LA':
        nom = LA_RES['NODOOR_LA'][1]
        log('    SCF (Mises max / nominal Mises without door %.1f MPa) = %.2f' % (nom, smax / nom))
        out['LPF_max'] = '%.3f' % (smax / nom)
    try:
        la_picture(tag)
    except Exception as exc:
        log('    (stress picture failed: %s)' % exc)
    return out


LA_RES = {}


# =====================================================================
# L22: fatigue runs (linear, bending only) and stress tables
# =====================================================================
def moment_at(y):
    """Hand calculation: bending moment (Nmm) at height y from the top force and the spread wind (beam theory)."""
    n = 2000
    dy = (H - y) / n
    msum = LOADS['F_top_N'] * (H - y)
    for i in range(n):
        eta = y + (i + 0.5) * dy
        r, t = geom_at(eta)
        msum += TRACTION * 2.0 * math.pi * r * dy * (eta - y)
    return msum


def fat_run(m, tag):
    m.StaticStep(name='FAT', previous='Initial', nlgeom=OFF)
    m.fieldOutputRequests['F-Output-1'].setValues(variables=('S', 'U', 'RF', 'RM'))
    add_loads(m, 'FAT')
    ok, wall = run_job(tag, tag)
    del mdb.models[tag]
    out = {'analysis': 'FAT', 'wall_time_s': '%.0f' % wall, 'status': 'OK' if ok else 'FAILED'}
    if not os.path.exists(tag + '.odb'):
        log('%s: fatigue-load run FAILED (no .odb, see %s.msg / .dat)' % (tag, tag))
        return out
    try:
        fat_export(tag)
    except Exception:
        import traceback
        log('    (stress table export failed:)\n' + traceback.format_exc())
        out['status'] = 'OK, export FAILED'
    try:
        fat_picture(tag)
    except Exception as exc:
        log('    (stress picture failed: %s)' % exc)
    return out


def fat_export(tag):
    """Node-averaged shell stresses (S11, S22, S12; shell local axes: 1 = hoop, 2 = axial on this vertical tower)
    at each section point (1 = one surface, 5 = the other) around the door, and on the +x line (NODOOR)."""
    odb = session.openOdb(name=tag + '.odb', readOnly=True)
    try:
        inst = odb.rootAssembly.instances['TOWER-1']
        xyz = dict((n.label, n.coordinates) for n in inst.nodes)
        fr = odb.steps['FAT'].frames[-1]
        # --- base reactions (equilibrium check) ---
        m_fe = M_BASE_TARGET
        try:
            rp = odb.rootAssembly.nodeSets['RP_BASE']
            rf = fr.fieldOutputs['RF'].getSubset(region=rp).values[0].data
            rm = fr.fieldOutputs['RM'].getSubset(region=rp).values[0].data
            m_fe = math.sqrt(rm[0] ** 2 + rm[1] ** 2 + rm[2] ** 2)
            with open('fat_reaction_%s.txt' % tag, 'w') as f:
                f.write('job,wind,RF1_N,RF2_N,RF3_N,RM1_Nmm,RM2_Nmm,RM3_Nmm,M_base_FE_Nmm,M_base_target_Nmm\n')
                f.write('%s,%s,%.6g,%.6g,%.6g,%.6g,%.6g,%.6g,%.6g,%.6g\n'
                        % (tag, CUR_WIND, rf[0], rf[1], rf[2], rm[0], rm[1], rm[2], m_fe, M_BASE_TARGET))
            log('    base reaction: shear %.4g N, moment %.4g Nmm (target %.4g, %+.2f %%)'
                % (math.sqrt(rf[0] ** 2 + rf[2] ** 2), m_fe, M_BASE_TARGET, 100.0 * (m_fe / M_BASE_TARGET - 1.0)))
        except Exception as exc:
            log('    (base reaction not read: %s - using the target moment)' % exc)
        # --- stresses ---
        sfield = fr.fieldOutputs['S']
        lbl = list(sfield.componentLabels)
        i11, i22, i12 = lbl.index('S11'), lbl.index('S22'), lbl.index('S12')
        es = sfield.getSubset(position=ELEMENT_NODAL)
        wy, wz = DOOR_H / 2.0 + FAT_PAD, DOOR_W / 2.0 + FAT_PAD
        strip = tag.startswith('NODOOR')
        acc_d, acc_s = {}, {}
        for v in es.values:
            c = xyz.get(v.nodeLabel)
            if c is None or c[0] <= 0.0:
                continue
            in_d = abs(c[1] - DOOR_YC) <= wy and abs(c[2]) <= wz
            in_s = strip and abs(c[2]) <= STRIP_Z
            if not (in_d or in_s):
                continue
            et = str(getattr(v, 'baseElementType', 'S'))
            d = v.data
            if not et.upper().startswith('S') or len(d) <= max(i11, i22, i12):
                continue                                  # frame beam elements
            sp = v.sectionPoint.number if v.sectionPoint is not None else 0
            key = (v.nodeLabel, sp)
            for acc, flag in ((acc_d, in_d), (acc_s, in_s)):
                if flag:
                    a_ = acc.setdefault(key, [0, 0.0, 0.0, 0.0])
                    a_[0] += 1
                    a_[1] += d[i11]
                    a_[2] += d[i22]
                    a_[3] += d[i12]
    finally:
        odb.close()

    def write(fname, acc):
        with open(fname, 'w') as f:
            f.write('node,sp,x_mm,y_mm,z_mm,n_avg,S11_hoop_MPa,S22_axial_MPa,S12_MPa\n')
            for (lab, sp) in sorted(acc):
                a_ = acc[(lab, sp)]
                c = xyz[lab]
                f.write('%d,%d,%.3f,%.3f,%.3f,%d,%.5f,%.5f,%.5f\n' % (lab, sp, c[0], c[1], c[2], a_[0],
                                                                       a_[1] / a_[0], a_[2] / a_[0], a_[3] / a_[0]))
        return len(acc)

    n_d = write('fat_door_%s.csv' % tag, acc_d)
    smax, where = 0.0, None
    for (lab, sp), a_ in acc_d.items():
        s11, s22, s12 = a_[1] / a_[0], a_[2] / a_[0], a_[3] / a_[0]
        rad = math.sqrt(((s11 - s22) / 2.0) ** 2 + s12 ** 2)
        p = max(abs((s11 + s22) / 2.0 + rad), abs((s11 + s22) / 2.0 - rad))
        if p > smax:
            smax, where = p, xyz[lab]
    if where is None:
        log('%s: fatigue-load run OK, but NO stresses found around the door' % tag)
        where = (0.0, 0.0, 0.0)
    log('%s: fatigue-load run OK (wind %s). %d node/surface values around the door -> fat_door_%s.csv; '
        'largest |principal stress| %.1f MPa at (x %.0f, y %.0f, z %.0f) mm = %.3f MPa per MNm of base moment'
        % (tag, CUR_WIND, n_d, tag, smax, where[0], where[1], where[2], smax / (m_fe / 1e9)))
    if strip:
        n_s = write('fat_strip_%s.csv' % tag, acc_s)
        # hand check at the door height: membrane axial stress M / (pi r^2 t) on the +x line
        vals = [((a_[2] / a_[0]), xyz[lab][1]) for (lab, sp), a_ in acc_s.items()]
        yy = min(vals, key=lambda q: abs(q[1] - DOOR_YC))[1]
        mem = [s for s, y_ in vals if abs(y_ - yy) < 1e-3]
        mem = pysum(mem) / len(mem)
        r, t = geom_at(yy)
        hand = moment_at(yy) / (math.pi * r * r * t)
        log('    %d values on the +x line -> fat_strip_%s.csv. Hand check at y = %.0f mm: FE axial membrane %.2f MPa, '
            'beam theory M/(pi r^2 t) = %.2f MPa (%+.2f %%)' % (n_s, tag, yy, mem, hand, 100.0 * (abs(mem) / hand - 1.0)))
    return smax


def fat_picture(tag):
    odb = session.openOdb(name=tag + '.odb', readOnly=True)
    vp = session.viewports[session.currentViewportName]
    vp.setValues(displayedObject=odb)
    vp.odbDisplay.display.setValues(plotState=(CONTOURS_ON_DEF,))
    vp.odbDisplay.setPrimaryVariable(variableLabel='S', outputPosition=INTEGRATION_POINT,
                                     refinement=(INVARIANT, 'Min. In-Plane Principal' if CUR_WIND == 'X'
                                                 else 'Max. In-Plane Principal'))
    vp.odbDisplay.commonOptions.setValues(deformationScaling=UNIFORM, uniformScaleFactor=1.0)
    vp.viewportAnnotationOptions.setValues(triad=OFF, title=OFF, state=OFF, compass=OFF, legend=ON)
    session.printOptions.setValues(vpDecorations=OFF, vpBackground=OFF, reduceColors=False)
    session.pngOptions.setValues(imageSize=(1600, 1200))
    vp.view.setValues(projection=PARALLEL, cameraTarget=(SECTIONS[0][3] / 2.0, DOOR_YC, 0.0),
                      cameraPosition=(SECTIONS[0][3] / 2.0 + 60000.0, DOOR_YC + 15000.0, 21000.0),
                      width=4.0 * DOOR_H)
    session.printToFile(fileName=tag + '_principal.png', format=PNG, canvasObjects=(vp,))


def la_picture(tag):
    odb = session.openOdb(name=tag + '.odb', readOnly=True)
    vp = session.viewports[session.currentViewportName]
    vp.setValues(displayedObject=odb)
    vp.odbDisplay.display.setValues(plotState=(CONTOURS_ON_DEF,))
    vp.odbDisplay.setPrimaryVariable(variableLabel='S', outputPosition=INTEGRATION_POINT, refinement=(INVARIANT, 'Mises'))
    vp.odbDisplay.commonOptions.setValues(deformationScaling=UNIFORM, uniformScaleFactor=1.0)
    vp.viewportAnnotationOptions.setValues(triad=OFF, title=OFF, state=OFF, compass=OFF, legend=ON)
    session.printOptions.setValues(vpDecorations=OFF, vpBackground=OFF, reduceColors=False)
    session.pngOptions.setValues(imageSize=(1600, 1200))
    vp.view.setValues(projection=PARALLEL, cameraTarget=(SECTIONS[0][3] / 2.0, DOOR_YC, 0.0),
                      cameraPosition=(SECTIONS[0][3] / 2.0 + 60000.0, DOOR_YC + 15000.0, 21000.0),
                      width=4.0 * DOOR_H)
    session.printToFile(fileName=tag + '_mises.png', format=PNG, canvasObjects=(vp,))


def door_picture(m, fname):
    """Mesh picture looking at the door (from +x)."""
    try:
        vp = session.viewports[session.currentViewportName]
        vp.setValues(displayedObject=m.parts['TOWER'])
        vp.partDisplay.setValues(mesh=ON)
        vp.viewportAnnotationOptions.setValues(triad=OFF, title=OFF, state=OFF, compass=OFF)
        session.printOptions.setValues(vpDecorations=OFF, vpBackground=OFF, reduceColors=False)
        session.pngOptions.setValues(imageSize=(1600, 1200))
        vp.view.setViewpoint(viewVector=(1.0, 0.25, 0.35), cameraUpVector=(0.0, 1.0, 0.0))
        vp.view.setValues(projection=PARALLEL, cameraTarget=(SECTIONS[0][3] / 2.0, DOOR_YC, 0.0),
                          cameraPosition=(SECTIONS[0][3] / 2.0 + 60000.0, DOOR_YC + 15000.0, 21000.0),
                          width=4.0 * DOOR_H)
        session.printToFile(fileName=fname, format=PNG, canvasObjects=(vp,))
    except Exception as exc:
        log('    (mesh picture failed: %s)' % exc)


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

    door_edges = add_door(m, p) if name.startswith('DOOR') else []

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

    if door_edges and name.startswith('DOORFR'):
        add_frame(m, p, door_edges)

    # --- Mesh ---
    n_circ, n_mer = mesh_numbers(mesh_factor)
    fine = 4.0 if '_fine4' in name else (2.0 if '_fine' in name else 1.0)   # mesh check: S01 finer (L21: _fine4; L22 names may end in _Z)
    techniques = {}
    for (nm, z0, z1, d0, d1, t) in SECTIONS:
        reg = p.sets[nm].faces
        used = None
        if door_edges and nm == 'S01':
            p.setMeshControls(regions=reg, elemShape=QUAD_DOMINATED, technique=FREE)
            techniques[nm] = 'FREE (door)'
            continue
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
        door_ids = set(e.index for e in door_edges)
        for eid in face.getEdges():
            e = p.edges[eid]
            if eid in door_ids:                            # edge of the door opening
                p.seedEdgeBySize(edges=(e,), size=DOOR_H_EL / fine, constraint=FINER)
            elif door_edges and nm == 'S01' and len(e.getVertices()) != 1:
                # seam line cut in two by the door: same element length as the rest of S01 (test 2: n_mer on each
                # short piece gave a strip of tiny elements under the door)
                p.seedEdgeBySize(edges=(e,), size=(z1 - z0) / n_mer[nm] / fine, constraint=FINER)
            elif door_edges and nm == 'S01' and fine > 1.0 and len(e.getVertices()) == 1 and e.pointOn[0][1] < 1.0:
                p.seedEdgeByNumber(edges=(e,), number=int(n_circ * fine), constraint=FIXED)   # base circle only
            elif len(e.getVertices()) == 1:               # full circle
                p.seedEdgeByNumber(edges=(e,), number=n_circ, constraint=FIXED)
            else:                                        # seam line (meridian)
                p.seedEdgeByNumber(edges=(e,), number=n_mer[nm], constraint=FIXED)
    p.generateMesh()
    n_shell = len(p.elements)
    n_expected = n_circ * pysum([n_mer[k] for k in n_mer])
    n_beam = len(p.sets['FRAME'].elements) if 'FRAME' in p.sets.keys() else 0
    n_shell = n_shell - n_beam
    log('    shell elements: %d (structured tower without door: %d), N around = %d, frame beam elements: %d'
        % (n_shell, n_expected, n_circ, n_beam))
    if door_edges and name.startswith('DOORFR') and n_beam == 0:
        raise RuntimeError('door frame has no beam elements')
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
    if FAT_MODE:     # L22: bending load only (no self-weight, no rotor weight); wind along +x or +z
        if LOAD_MODE != 'DIST':
            raise RuntimeError('L22 fatigue runs need IEA_LOAD=DIST')
        if CUR_WIND == 'Z':
            m.ConcentratedForce(name='F_TOP', createStepName=step, region=a.sets['TIP'], cf3=LOADS['F_top_N'])
            vec = ((0.0, 0.0, 0.0), (0.0, 0.0, 1.0))
        else:
            m.ConcentratedForce(name='F_TOP', createStepName=step, region=a.sets['TIP'], cf1=LOADS['F_top_N'])
            vec = ((0.0, 0.0, 0.0), (1.0, 0.0, 0.0))
        it = a.instances['TOWER-1']
        if 'SHELL_ALL' not in a.surfaces.keys():
            a.Surface(name='SHELL_ALL', side1Faces=it.faces)
        m.SurfaceTraction(name='WIND', createStepName=step, region=a.surfaces['SHELL_ALL'],
                          magnitude=TRACTION, directionVector=vec,
                          distributionType=UNIFORM, traction=GENERAL, follower=OFF, resultant=ON)
        return
    # F along +x; moment about z in the same sense as the moment of F; V downward
    m.ConcentratedForce(name='F_V', createStepName=step, region=a.sets['TIP'],
                        cf1=LOADS['F_top_N'], cf2=-LOADS['V_top_N'])
    if LOAD_MODE == 'DIST':
        it = a.instances['TOWER-1']
        if 'SHELL_ALL' not in a.surfaces.keys():
            a.Surface(name='SHELL_ALL', side1Faces=it.faces)
        m.SurfaceTraction(name='WIND', createStepName=step, region=a.surfaces['SHELL_ALL'],
                          magnitude=TRACTION, directionVector=((0.0, 0.0, 0.0), (1.0, 0.0, 0.0)),
                          distributionType=UNIFORM, traction=GENERAL, follower=OFF, resultant=ON)
    else:
        m.Moment(name='M_TOP', createStepName=step, region=a.sets['TIP'], cm3=-LOADS['M_top_Nmm'])
    m.Gravity(name='SELF_WEIGHT', createStepName=step, comp2=-GRAV)



# =====================================================================
# Jobs (same as the verified 8-MW Step 2, version 4)
# =====================================================================
MOMENT_AVG_USER = 4000.0   # Nmm: user-defined 'average moment' for the moment convergence check (see below)


def set_moment_tolerance(m, step):
    """Fix for 'TOO MANY ATTEMPTS' in increment 1 of the large models (step 3, 29 Nov 2026):
    the forces converged, but the moment residual at the top reference point stayed at about 8 Nmm while the
    corrections were 1e-12 (round-off noise in 3.1 million equations). Abaqus compares it with 0.5 % of the
    average moment (583 Nmm -> 2.9 Nmm), so it never 'converges'. Here the average moment for this check is set to
    4000 Nmm (tolerance 20 Nmm). The applied moments are about 1e10 Nmm, so this changes nothing physically.
    Same as *CONTROLS, PARAMETERS=FIELD, FIELD=ROTATION with q_u = 4000."""
    vals = (0.005, 0.01, 0.0, MOMENT_AVG_USER, 0.02, 1e-05, 0.001, 1e-08, 1.0, 1e-05, 1e-08)
    try:
        m.steps[step].control.setValues(allowPropagation=OFF, resetDefaultValues=OFF, rotationField=vals)
        log('    moment convergence check: user average moment %.0f Nmm (tolerance %.0f Nmm)'
            % (MOMENT_AVG_USER, 0.005 * MOMENT_AVG_USER))
        return
    except Exception as exc:
        log('    (step control via setValues failed: %s - using the keyword instead)' % exc)
    m.keywordBlock.synchVersions(storeNodesAndElements=False)
    blk = m.keywordBlock.sieBlocks
    for i, b in enumerate(blk):
        if b.strip().lower().startswith('*static, riks'):
            m.keywordBlock.insert(i, '*Controls, parameters=field, field=rotation\n'
                                     '0.005, 0.01, 0., %.1f' % MOMENT_AVG_USER)
            log('    moment convergence check set with *Controls keyword (q_u = %.0f Nmm)' % MOMENT_AVG_USER)
            return
    raise RuntimeError('could not set the moment convergence tolerance')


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


def write_imperfect_input(model_name, job_name, shape, sf):
    """Write the input file of the model, then move every TOWER node by sf x (normalised) mode shape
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
    ok = False
    if os.path.exists(job_name + '.sta'):
        with open(job_name + '.sta', 'r') as f:
            ok = 'COMPLETED SUCCESSFULLY' in f.read().upper()
    return ok, time.time() - t0


def riks_history(job_name):
    """Load factor LPF = -RF1 / F (base reaction / top force) and top deflection U1, per increment."""
    odb = session.openOdb(name=job_name + '.odb', readOnly=True)
    out = {'lpf': [], 'u1': []}
    try:
        step = odb.steps['RIKS']
        for key in step.historyRegions.keys():
            hr = step.historyRegions[key]
            if 'RF1' in hr.historyOutputs.keys():
                out['lpf'] = [-d[1] / H_REF for d in hr.historyOutputs['RF1'].data]
            if 'U1' in hr.historyOutputs.keys():
                out['u1'] = [d[1] for d in hr.historyOutputs['U1'].data]
    finally:
        odb.close()
    with open('curve_%s.csv' % job_name, 'w') as f:
        f.write('increment,LPF,U1_top_mm\n')
        for i in range(len(out['lpf'])):
            f.write('%d,%.5f,%s\n' % (i, out['lpf'][i], ('%.3f' % out['u1'][i]) if i < len(out['u1']) else ''))
    return out


# =====================================================================
# Dent shapes from Step 1
# =====================================================================
def load_shapes():
    path = None
    cands = (['LBA_DIST.odb'] if LOAD_MODE == 'DIST' else []) + [os.path.join('..', STEP1_DIR, nm) for nm in STEP1_LBA]
    for p in cands:
        if os.path.exists(p):
            try:
                cal.read_mode(p, 1)
                path = p
                break
            except Exception:
                continue
    if path is None:
        raise RuntimeError('no Step 1 buckling result with modes found in ..\\%s (%s)' % (STEP1_DIR, ', '.join(STEP1_LBA)))
    log('Dent shapes from %s' % path)
    if LOAD_MODE == 'DIST' and not path.startswith('LBA_DIST'):
        raise RuntimeError('LBA_DIST.odb (buckling shape for the spread wind load) not found - run LBA_DIST first')
    shapes = {}
    found_s08 = False
    for k in range(1, 11):
        try:
            ev, coords, disp = cal.read_mode(path, k)
        except Exception:
            break
        peak, cp, prof = cal.meridian_profile(coords, disp)
        sec = section_at(cp[1])
        key = None
        if k == 1:
            key = 'M1'
        elif sec == 'S08' and not found_s08:
            key, found_s08 = 'S08', True
        log('  mode %2d: R_cr = %.4f, largest buckle at z = %.2f m in %s%s'
            % (k, ev, (cp[1] + Z_BASE) / 1000.0, sec, ('   <- dent shape ' + key) if key else ''))
        if key is None:
            continue
        r, t = geom_at(cp[1])
        c = cal.calibrate(coords, disp, r, t)
        norm = dict((lab, (u[0] / peak, u[1] / peak, u[2] / peak)) for lab, u in disp.items())
        shapes[key] = {'mode': k, 'eig': ev, 'z_m': (cp[1] + Z_BASE) / 1000.0, 'section': sec,
                       'r': r, 't': t, 'cal': c, 'shape': norm}
        if found_s08 and 'M1' in shapes:
            break
    with open('dent_calibration%s.txt' % SUFFIX, 'w') as f:
        f.write('Dent calibration (prEN 1993-1-6, meridional gauge l_gx = 4 sqrt(r t)), mesh %.2f\n\n' % MESH_FACTOR)
        for key in sorted(shapes):
            s = shapes[key]
            c = s['cal']
            f.write('%s: mode %d, R_cr = %.4f, buckle at z = %.2f m (%s), r = %.1f mm, t = %.3f mm, l_gx = %.1f mm\n'
                    % (key, s['mode'], s['eig'], s['z_m'], s['section'], s['r'], s['t'], c['lg']))
            for sg in (+1, -1):
                f.write('   sign %+d: gauge depth %.3f (peak = 1)  c_delta = %.3f\n' % (sg, c['delta_m'][sg], c['c_delta'][sg]))
            for q in ('A', 'B', 'C'):
                f.write('   class %s: delta_0 = %.2f mm, SF(+1) = %+.3f mm, SF(-1) = %+.3f mm\n'
                        % (q, cal.U0[q] * c['lg'], cal.scale_factor(c, +1, q), cal.scale_factor(c, -1, q)))
    log(open('dent_calibration%s.txt' % SUFFIX).read())
    return shapes


# =====================================================================
# Weld depressions (step 6)
# =====================================================================
WELD_CRIT_Z = {'POINT': 119000.0, 'DIST': 106000.0}    # mm, girth weld where the buckle formed in step 2 / 3


def _rt_unit(x, lam):
    a = math.pi * abs(x) / lam
    return math.exp(-a) * (math.cos(a) + math.sin(a))


def weld_shape(m, which, q):
    """Node displacements {label: (u1, u2, u3)} [mm] of the weld depressions, and a description."""
    welds = []
    for k in range(len(SECTIONS) - 1):
        nb, z0b, z1b, d0b, d1b, tb = SECTIONS[k]
        na, z0a, z1a, d0a, d1a, ta = SECTIONS[k + 1]
        dw = 0.5 * (d1b + d0a)
        lam_b = math.pi * math.sqrt((dw / 2.0 - tb / 2.0) * tb) / (3.0 * (1.0 - NU ** 2)) ** 0.25
        lam_a = math.pi * math.sqrt((dw / 2.0 - ta / 2.0) * ta) / (3.0 * (1.0 - NU ** 2)) ** 0.25
        tthin = min(tb, ta)
        lg = 4.0 * math.sqrt((dw / 2.0 - tthin / 2.0) * tthin)
        # gauge depth of the unit shape (peak 1), measured like the mode dents (calibrate_dent.gauge_depth, rod)
        n = 2400
        prof = []
        for i in range(n + 1):
            x = -3.0 * lg + 6.0 * lg * i / float(n)
            prof.append((x, -_rt_unit(x, lam_a if x >= 0 else lam_b)))
        gd, _ = cal.gauge_depth(prof, lg, step=6.0 * lg / n)
        d0 = cal.U0[q] * lg / gd
        welds.append({'z': z1b, 'below': nb, 'above': na, 'lam_b': lam_b, 'lam_a': lam_a, 'lg': lg, 'gd': gd, 'd0': d0})
    if which == 'W_CRIT':
        zc = WELD_CRIT_Z[LOAD_MODE]
        welds = [min(welds, key=lambda w: abs(w['z'] - zc))]
    p = m.parts['TOWER']
    shape = {}
    for nd in p.nodes:
        x, y, z = nd.coordinates
        r = math.sqrt(x * x + z * z)
        if r < 1.0:
            continue
        zz = y + Z_BASE
        w = 0.0
        for wd in welds:
            dz = zz - wd['z']
            lam = wd['lam_a'] if dz >= 0 else wd['lam_b']
            if abs(dz) < 8.0 * lam:
                w -= wd['d0'] * _rt_unit(dz, lam)
        if w != 0.0:
            shape[nd.label] = (w * x / r, 0.0, w * z / r)
    lines = ['weld depressions %s, class %s (U0 = %.3f), %d weld(s):' % (which, q, cal.U0[q], len(welds))]
    for wd in welds:
        lines.append('   weld at z = %.2f m (%s/%s): lam = %.0f / %.0f mm, l_gx = %.0f mm, gauge depth of unit shape %.3f '
                     '-> peak depth d0 = %.2f mm (gauge depth = U0 l_gx = %.2f mm)'
                     % (wd['z'] / 1000.0, wd['below'], wd['above'], wd['lam_b'], wd['lam_a'], wd['lg'], wd['gd'],
                        wd['d0'], cal.U0[q] * wd['lg']))
    return shape, '\n'.join(lines)


# =====================================================================
# Main
# =====================================================================
NL_COLS = ['run', 'job', 'analysis', 'dent_shape', 'sign', 'FTQC', 'SF_mm', 'n_increments', 'LPF_max',
           'LPF_last', 'U1_top_at_max_mm', 'check_needs', 'passes', 'wall_time_s', 'status']


def main():
    if not os.path.exists(WORK_DIR):
        os.makedirs(WORK_DIR)
    os.chdir(WORK_DIR)
    if os.path.exists('run_log%s.txt' % SUFFIX):
        os.remove('run_log%s.txt' % SUFFIX)
    need = GAMMA_F * GAMMA_M1
    log('IEA 15 MW tower - L22 FATIGUE (IEA_STAGE=FAT) / STEP 7 door (stage %s) / STEP 6 / STEP 2 method' % STAGE)
    log('IEA 15 MW tower - STEP 6 (weld depressions) / STEP 2 method: GMNA, GMNIA, MNA  (script version 2), mesh factor %.2f, part "%s", %d core(s), runs: %s'
        % (MESH_FACTOR, PART or 'all', NUM_CPUS, ', '.join([r[0] for r in RUNS])))
    log('Loads (characteristic): F = %.4g N, M_top = %.4g Nmm, V = %.4g N + self-weight; f_y = %g MPa; '
        'design check needs LPF >= %.3f' % (LOADS['F_top_N'], LOADS['M_top_Nmm'], LOADS['V_top_N'], FY, need))
    log('Load shape %s: F_top = %.4g N%s, base moment target %.4g Nmm, LPF = -RF1 / %.4g N'
        % (LOAD_MODE, LOADS['F_top_N'], (', wind traction %.4g MPa (total %.4g N, base moment %.4g Nmm), no top moment'
                                          % (TRACTION, Q_DIST, M_DIST)) if LOAD_MODE == 'DIST' else
           (', top moment %.4g Nmm' % LOADS['M_top_Nmm']), M_BASE_TARGET, H_REF))
    shapes = None
    rows = []
    for i, (tag, ana, s, q, shp) in enumerate(RUNS):
        row = {'run': i + 1, 'job': tag, 'analysis': ana, 'dent_shape': shp or '', 'sign': s if s else '',
               'FTQC': q, 'check_needs': '%.3f' % need}
        try:
            if ana == 'GMNIA' and shapes is None and not str(shp).startswith('W_'):
                shapes = load_shapes()
            if ana == 'GMNIA' and not str(shp).startswith('W_') and shp not in shapes:
                raise RuntimeError('dent shape %s not found among the first 10 modes' % shp)
            if ana == 'FAT':
                globals()['CUR_WIND'] = 'Z' if tag.endswith('_Z') else 'X'
            m, n_sh, n_c = build_model(tag, MESH_FACTOR)
            if STAGE == 'GEOM':
                mdb.saveAs(pathName=tag + '_model.cae')
                door_picture(m, tag + '_mesh.png')
                log('%s: GEOM stage - model built and meshed (%d shell elements). Not run.' % (tag, n_sh))
                row['status'] = 'GEOM only'
                rows.append(row)
                continue
            if ana == 'FAT':
                row.update(fat_run(m, tag))
                rows.append(row)
                continue
            if ana == 'LA':
                row.update(la_run(m, tag))
                rows.append(row)
                continue
            m.materials['STEEL'].Plastic(table=((FY, 0.0),))
            if ana == 'LBA':
                m.BuckleStep(name='LBA', previous='Initial', numEigen=10, eigensolver=SUBSPACE,
                             vectors=20, maxIterations=300)
                m.fieldOutputRequests['F-Output-1'].setValues(variables=('U',))
                add_loads(m, 'LBA')
                log('%s: %d shell elements, linear buckling (subspace, 10 modes)' % (tag, n_sh))
                ok, wall = run_job(tag, tag)
                del mdb.models[tag]
                row['wall_time_s'] = '%.0f' % wall
                row['status'] = 'OK' if ok else 'FAILED (see .msg/.dat)'
                if ok:
                    try:
                        for k in range(1, 11):
                            ev, coords, disp = cal.read_mode(tag + '.odb', k)
                            peak, cp, prof = cal.meridian_profile(coords, disp)
                            log('    mode %2d: R_cr = %.4f, largest buckle at z = %.2f m in %s'
                                % (k, ev, (cp[1] + Z_BASE) / 1000.0, section_at(cp[1])))
                            if k == 1:
                                row['LPF_max'] = '%.4f' % ev
                    except Exception as exc:
                        log('    (modes read: %s)' % exc)
                rows.append(row)
                continue
            if ana == 'MNA':
                m.StaticRiksStep(name='RIKS', previous='Initial', nlgeom=OFF, maxNumInc=100,
                                 initialArcInc=0.1, maxArcInc=0.1, minArcInc=1e-08)
            else:
                m.StaticRiksStep(name='RIKS', previous='Initial', nlgeom=ON, maxNumInc=MAX_INC_GMN,
                                 initialArcInc=0.05, maxArcInc=0.05, minArcInc=1e-08, maxLPF=MAX_LPF)
            set_moment_tolerance(m, 'RIKS')
            m.fieldOutputRequests['F-Output-1'].setValues(variables=('S', 'PEEQ', 'U', 'UR', 'RF', 'RM'),
                                                         frequency=10)
            a = m.rootAssembly
            m.HistoryOutputRequest(name='H-BASE', createStepName='RIKS', variables=('RF1', 'RF2', 'RM3'),
                                   region=a.sets['RP_BASE'], frequency=1)
            m.HistoryOutputRequest(name='H-TIP', createStepName='RIKS', variables=('U1', 'U2'),
                                   region=a.sets['TIP'], frequency=1)
            add_loads(m, 'RIKS')
            if ana == 'GMNIA' and str(shp).startswith('W_'):
                wshape, wtxt = weld_shape(m, shp, q)
                log('%s: %d shell elements, %s' % (tag, n_sh, wtxt))
                row['SF_mm'] = '%.3f' % max([abs(u[0]) + abs(u[2]) for u in wshape.values()] + [0.0])
                if not (REUSE_FINISHED_JOBS and job_done(tag)):
                    moved = write_imperfect_input(tag, tag, wshape, 1.0)
                    log('    weld depressions applied to %d nodes' % moved)
                    if moved == 0:
                        raise RuntimeError('no nodes were moved - imperfection not applied')
                ok, wall = run_input_job(tag)
            elif ana == 'GMNIA':
                sf = cal.scale_factor(shapes[shp]['cal'], s, q)
                row['SF_mm'] = '%.3f' % sf
                log('%s: %d shell elements, dent %s (mode %d) x %+.3f mm' % (tag, n_sh, shp, shapes[shp]['mode'], sf))
                if not (REUSE_FINISHED_JOBS and job_done(tag)):
                    moved = write_imperfect_input(tag, tag, shapes[shp]['shape'], sf)
                    log('    imperfection applied to %d nodes' % moved)
                    if moved == 0:
                        raise RuntimeError('no nodes were moved - imperfection not applied')
                ok, wall = run_input_job(tag)
            else:
                log('%s: %d shell elements, perfect shell' % (tag, n_sh))
                ok, wall = run_job(tag, tag)
            del mdb.models[tag]
            row['wall_time_s'] = '%.0f' % wall
            if os.path.exists(tag + '.odb'):
                h = riks_history(tag)
                lpf = h['lpf']
                if lpf:
                    k = lpf.index(max(lpf))
                    res = lpf[-1] if ana == 'MNA' else max(lpf)
                    row.update({'n_increments': len(lpf) - 1, 'LPF_max': '%.4f' % max(lpf),
                                'LPF_last': '%.4f' % lpf[-1],
                                'U1_top_at_max_mm': ('%.1f' % h['u1'][k]) if len(h['u1']) > k else '',
                                'passes': ('yes' if res >= need else 'NO') if ana == 'GMNIA' else '',
                                'status': 'OK' if ok else 'ENDED EARLY (normal after buckling - check)'})
                    log('    %s = %.4f, %d increments, last LPF %.4f%s'
                        % ('R_pl (last increment)' if ana == 'MNA' else 'max LPF', res, len(lpf) - 1, lpf[-1],
                           ('  ->  design check %s (needs %.3f)' % ('PASSES' if res >= need else 'FAILS', need))
                           if ana == 'GMNIA' else ''))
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
        with open('nonlinear_results%s.csv' % SUFFIX, 'w') as f:
            f.write(','.join(NL_COLS) + '\n')
            for r in rows:
                f.write(','.join([str(r.get(c, '')) for c in NL_COLS]) + '\n')
    with open('summary_step2%s.txt' % SUFFIX, 'w') as f:
        f.write('IEA 15 MW tower - nonlinear buckling (mesh %.2f). Design check: LPF >= %.3f\n\n' % (MESH_FACTOR, need))
        for r in rows:
            f.write('%-14s %-5s dent %-4s %2s %s  SF %8s mm  LPF max %8s  last %8s  %-4s %s\n'
                    % (r['job'], r['analysis'], r.get('dent_shape', ''), r.get('sign', ''), r['FTQC'],
                       r.get('SF_mm', ''), r.get('LPF_max', ''), r.get('LPF_last', ''), r.get('passes', ''),
                       r.get('status', '')))
    log(open('summary_step2%s.txt' % SUFFIX).read())
    log('Done. Results in %s' % os.getcwd())


main()
