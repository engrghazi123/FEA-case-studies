# -*- coding: utf-8 -*-
"""
Case 19 (S20) - IEA 15 MW tower + monopile: how much does the SOIL change the first natural frequency?

Case 03 (step 4) found 0.179 Hz with the monopile CLAMPED at the seabed; the NREL report gives 0.170 Hz with a soil
model. This script runs the same shell model (S4R, same mesh rule, same masses as Case 03 step 4) with different
foundations, all as Abaqus/Standard frequency steps:

  SOIL_CLAMP        clamped at the seabed (z = -30 m)                      -> should repeat Case 03: 0.1792 Hz
  SOIL_NREL         springs at the seabed from the NREL report (Appendix B.2, Eq. B.16-B.22; G = 140 MPa,
                    nu = 0.4, r0 = 5 m, embedment h = 45 m): horizontal, rocking, vertical, torsion
  SOIL_PY35/38/40   pile modelled down to its toe (z = -75 m, t = 55.341 mm, IEA yaml) with distributed lateral
                    springs = initial slope of the DNV-RP-C212 (App. B.1.3) / API p-y curves for sand,
                    E_py = k X, k = 226 - 20.6 phi + 0.423 phi^2 (MPa/m), friction angle phi = 35 / 38 / 40 deg
                    (dense sand: my pick; the report gives no friction angle). Toe: vertical and torsion springs
                    (NREL formulas) so that the model has no free rigid-body motion.
  SOIL_CLAMP_WATER, SOIL_PY38_WATER
                    + water that moves with the pile below the water line (z = -30 ... 0 m): added mass outside
                    (C_a = 1) and the water inside the pile, rho_w R per unit area each (upper bound).
Checks: SOIL_CLAMP against Case 03 (0.1792 Hz); every model against a beam model (beam_soil_check.py).
RUN (server): run_S20_ALL.bat = 2 chains x 4 cores (abaqus python iea15mw_soil_frequency.py; no Abaqus/CAE needed).
Results: results_soil/soil_frequencies_A.csv and _B.csv, run_log_A.txt and _B.txt (SOIL_LOG sets the suffix).   UNITS: mm, N, tonne, s.
"""
from __future__ import print_function
import os
import math
import subprocess
import time

# ---------------------------------------------------------------- settings
E_MOD, NU = 200000.0, 0.3                 # MPa (as Case 03)
RHO = 7800.0 * 1.07 * 1.0e-12             # t/mm^3, outfitting 1.07
RNA_MASS_T = 1017.0
RNA_I = (1.26e7 * 1e3, 2.0e8 * 1e3, 2.1e8 * 1e3)   # t mm^2: about x (roll), y (tilt: fore-aft is x), z (yaw, vertical)
TP_MASS_T = 100.0                         # at z = 15 m
F_REPORT = 0.170
C_MERID, C_CIRC = 0.172, 0.344
MESH_FACTOR = float(os.environ.get('SOIL_MESH', '0.5'))     # as Case 03 step 4 (FREQ_MONO_m050)
Z_SEABED, Z_TOE = -30000.0, -75000.0
T_EMBED = 55.341                          # mm, IEA yaml: monopile -75 ... -30 m
G_SOIL, NU_SOIL = 140.0, 0.4              # MPa, NREL report Table 4-1
RHO_W = 1025.0e-12                        # t/mm^3
N_MODES = 10
NUM_CPUS = int(os.environ.get('SOIL_CPUS', '4'))
ONLY = [s.strip() for s in os.environ.get('SOIL_ONLY', '').split(',') if s.strip()]
ABQ = os.environ.get('ABQ_CMD', 'abaqus').strip().strip('"')
LOG_SUFFIX = os.environ.get('SOIL_LOG', '').strip()          # chains on one server write separate logs
WORK_DIR = 'results_soil'
HERE = os.path.dirname(os.path.abspath(__file__))
JOBS = [  # name, foundation, friction angle, water
    ('SOIL_CLAMP', 'CLAMP', None, False),
    ('SOIL_NREL', 'NREL', None, False),
    ('SOIL_PY35', 'PY', 35.0, False),
    ('SOIL_PY38', 'PY', 38.0, False),
    ('SOIL_PY40', 'PY', 40.0, False),
    ('SOIL_CLAMP_WATER', 'CLAMP', None, True),
    ('SOIL_PY38_WATER', 'PY', 38.0, True),
]


def log(msg):
    print(msg)
    with open('run_log%s.txt' % (('_' + LOG_SUFFIX) if LOG_SUFFIX else ''), 'a') as f:
        f.write(msg + '\n')


def nrel_springs():
    """NREL/TP-5000-75698 Appendix B.2 (embedded disk): N/mm and N mm/rad."""
    g, nu, r0, h = G_SOIL, NU_SOIL, 5000.0, Z_SEABED - Z_TOE
    eta_z = 1.0 + 0.6 * (1.0 - nu) * h / r0
    eta_x = 1.0 + 0.55 * (2.0 - nu) * h / r0
    eta_r = 1.0 + 1.2 * (1.0 - nu) * h / r0 + 0.2 * (2.0 - nu) * (h / r0) ** 3
    kz = 4.0 * g * r0 / (1.0 - nu) * eta_z
    kx = 32.0 * (1.0 - nu) * g * r0 / (7.0 - 8.0 * nu) * eta_x
    kr = 8.0 * g * r0 ** 3 / (3.0 * (1.0 - nu)) * eta_r
    kt = 16.0 * g * r0 ** 3 / 3.0
    return dict(kx=kx, kz=kz, kr=kr, kt=kt)


def k_py(phi):
    """Initial modulus of subgrade reaction (MPa/m), DNVGL-RP-C212 App. B.1.3.2 (34 <= phi <= 42 deg)."""
    return 226.0 - 20.6 * phi + 0.423 * phi * phi


# ---------------------------------------------------------------- geometry
def read_rows(path):
    rows = []
    for line in open(path):
        line = line.strip()
        if not line or line.startswith('#') or line.lower().startswith('z'):
            continue
        z, d, t = [float(v) for v in line.split(',')[:3]]
        rows.append((z * 1000.0, d * 1000.0, t))
    return rows


def sections(embed):
    """[(z0, z1, D0, D1, t)] bottom to top, mm (same grouping as Case 03: one section per wall thickness)."""
    rows = read_rows(os.path.join(HERE, 'data', 'iea15mw_monopile_geometry.csv'))
    tw = read_rows(os.path.join(HERE, 'data', 'iea15mw_tower_geometry.csv'))
    rows += tw                                         # tower starts at z = 15 m (new thickness group)
    groups = []
    for r in rows:
        if groups and abs(groups[-1][-1][2] - r[2]) < 1e-9:
            groups[-1].append(r)
        else:
            groups.append([r])
    secs = []
    for g in groups:
        z0 = secs[-1][1] if secs else g[0][0]
        secs.append((z0, g[-1][0], g[0][1], g[-1][1], g[0][2]))
    if embed:
        secs.insert(0, (Z_TOE, Z_SEABED, 10000.0, 10000.0, T_EMBED))
    return secs


def build_mesh(secs):
    cm, cc = C_MERID / MESH_FACTOR, C_CIRC / MESH_FACTOR
    nc = 0.0
    nmer = []
    for (z0, z1, d0, d1, t) in secs:
        rm = (d0 + d1) / 4.0 - t / 2.0
        nc = max(nc, 2.0 * math.pi * rm / (cc * math.sqrt(rm * t)))
        nmer.append(int(math.ceil((z1 - z0) / (cm * math.sqrt(rm * t)))))
    nc = int(math.ceil(nc / 4.0) * 4)
    # ring levels: (z, r_mid, section index of the element above)
    levels = []
    for k, (z0, z1, d0, d1, t) in enumerate(secs):
        for j in range(nmer[k]):
            s = float(j) / nmer[k]
            z = z0 + s * (z1 - z0)
            if j == 0 and k > 0:
                tb = secs[k - 1][4]
                r = d0 / 2.0 - (t + tb) / 4.0           # joint: mean of the two walls (as Case 03)
            else:
                r = (d0 + s * (d1 - d0)) / 2.0 - t / 2.0
            levels.append((z, r))
    z0, z1, d0, d1, t = secs[-1]
    levels.append((z1, d1 / 2.0 - t / 2.0))
    nodes = []
    for i, (z, r) in enumerate(levels):
        for j in range(nc):
            a = 2.0 * math.pi * j / nc
            nodes.append((i * nc + j + 1, r * math.cos(a), r * math.sin(a), z))
    elems = []          # (id, section index, n1..n4)
    i = 0
    for k in range(len(secs)):
        for _ in range(nmer[k]):
            for j in range(nc):
                n1 = i * nc + j + 1
                n2 = i * nc + (j + 1) % nc + 1
                elems.append((len(elems) + 1, k, n1, n2, n2 + nc, n1 + nc))
            i += 1
    return nc, levels, nodes, elems


def ring(i, nc):
    return list(range(i * nc + 1, i * nc + nc + 1))


def lines8(v):
    out = []
    for i in range(0, len(v), 8):
        out.append(', '.join(str(x) for x in v[i:i + 8]))
    return out


def write_input(name, found, phi, water):
    secs = sections(found == 'PY')
    nc, levels, nodes, elems = build_mesh(secs)
    zs = [z for z, r in levels]
    nn = len(nodes)
    i_base = 0
    i_top = len(levels) - 1
    i_tp = min(range(len(zs)), key=lambda q: abs(zs[q] - 15000.0))
    i_sea = min(range(len(zs)), key=lambda q: abs(zs[q] - Z_SEABED))
    rp_base, rp_tip, rp_tp = nn + 1, nn + 2, nn + 3
    L = []
    A = L.append
    A('*HEADING')
    A('%s: IEA 15 MW tower + monopile, foundation %s%s%s, mesh factor %g' % (
        name, found, '' if phi is None else ', phi %g deg' % phi, ', with water mass' if water else '', MESH_FACTOR))
    A('*NODE')
    for (n, x, y, z) in nodes:
        A('%d, %.4f, %.4f, %.4f' % (n, x, y, z))
    A('%d, 0., 0., %.4f' % (rp_base, zs[i_base]))
    A('%d, 0., 0., %.4f' % (rp_tip, zs[i_top]))
    A('%d, 0., 0., %.4f' % (rp_tp, zs[i_tp]))
    for k in range(len(secs)):
        A('*ELEMENT, TYPE=S4R, ELSET=SEC%02d' % k)
        for e in elems:
            if e[1] == k:
                A('%d, %d, %d, %d, %d' % (e[0], e[2], e[3], e[4], e[5]))
    for k, (z0, z1, d0, d1, t) in enumerate(secs):
        A('*SHELL SECTION, ELSET=SEC%02d, MATERIAL=STEEL' % k)
        A('%.4f, 5' % t)
    A('*MATERIAL, NAME=STEEL')
    A('*ELASTIC')
    A('%g, %g' % (E_MOD, NU))
    A('*DENSITY')
    A('%.6e' % RHO)
    for nm, i in (('BASE_RING', i_base), ('TOP_RING', i_top), ('TP_RING', i_tp)):
        A('*NSET, NSET=%s' % nm)
        L.extend(lines8(ring(i, nc)))
    for nm, n in (('RP_BASE', rp_base), ('TIP', rp_tip), ('TP_RP', rp_tp)):
        A('*NSET, NSET=%s' % nm)
        A(str(n))
    for nm, rp, kind in (('BASE', rp_base, 'KINEMATIC'), ('TOP', rp_tip, 'KINEMATIC'), ('TP', rp_tp, 'DISTRIBUTING')):
        A('*SURFACE, TYPE=NODE, NAME=%s_S' % nm)
        A('%s_RING, 1.' % nm)
        A('*COUPLING, CONSTRAINT NAME=C_%s, REF NODE=%d, SURFACE=%s_S' % (nm, rp, nm))
        A('*' + kind)
        if kind == 'DISTRIBUTING':
            pass
    eid = len(elems)
    # masses
    eid += 1
    A('*ELEMENT, TYPE=MASS, ELSET=M_RNA')
    A('%d, %d' % (eid, rp_tip))
    A('*MASS, ELSET=M_RNA')
    A('%g' % RNA_MASS_T)
    eid += 1
    A('*ELEMENT, TYPE=ROTARYI, ELSET=I_RNA')
    A('%d, %d' % (eid, rp_tip))
    A('*ROTARY INERTIA, ELSET=I_RNA')
    A('%.4e, %.4e, %.4e' % RNA_I)
    eid += 1
    A('*ELEMENT, TYPE=MASS, ELSET=M_TP')
    A('%d, %d' % (eid, rp_tp))
    A('*MASS, ELSET=M_TP')
    A('%g' % TP_MASS_T)
    # foundation
    sp = nrel_springs()
    springs = []          # (elset, node, dof, k)
    if found == 'NREL':
        for dof, k in ((1, sp['kx']), (2, sp['kx']), (3, sp['kz']), (4, sp['kr']), (5, sp['kr']), (6, sp['kt'])):
            springs.append(('SP_BASE_%d' % dof, [rp_base], dof, k))
    elif found == 'PY':
        kpy = k_py(phi)
        for i in range(i_base, i_sea + 1):
            zi = zs[i]
            dz_lo = (zs[i] - zs[i - 1]) / 2.0 if i > i_base else 0.0
            dz_hi = (zs[i + 1] - zs[i]) / 2.0 if i < i_sea else 0.0
            depth = (Z_SEABED - zi) / 1000.0              # m below the seabed
            kring = kpy * depth * (dz_lo + dz_hi)          # MPa/m * m = N/mm^2, x mm = N/mm for the whole ring
            if kring <= 0.0:
                continue
            for dof in (1, 2):
                springs.append(('SP_L%03d_%d' % (i, dof), ring(i, nc), dof, kring / nc))
        springs.append(('SP_TOE_3', [rp_base], 3, sp['kz']))
        springs.append(('SP_TOE_6', [rp_base], 6, sp['kt']))
    for (es, nl, dof, k) in springs:
        A('*ELEMENT, TYPE=SPRING1, ELSET=%s' % es)
        for n in nl:
            eid += 1
            A('%d, %d' % (eid, n))
        A('*SPRING, ELSET=%s' % es)
        A('%d' % dof)
        A('%.6e' % k)
    if water:
        sub = [e[0] for e in elems if Z_SEABED - 1.0 <= 0.5 * (zs[(e[2] - 1) // nc] + zs[(e[4] - 1) // nc]) <= 0.0]
        A('*ELSET, ELSET=SUBMERGED')
        L.extend(lines8(sub))
        A('*NONSTRUCTURAL MASS, ELSET=SUBMERGED, UNITS=MASS PER AREA')
        A('%.6e' % (2.0 * RHO_W * 5000.0))
    if found == 'CLAMP':
        A('*BOUNDARY')
        A('RP_BASE, ENCASTRE')
    A('*STEP, NAME=FREQ')
    A('*FREQUENCY, EIGENSOLVER=LANCZOS')
    A('%d, , , , ,' % N_MODES)
    A('*OUTPUT, FIELD, VARIABLE=PRESELECT')
    A('*NODE PRINT, NSET=TIP')
    A('U')
    A('*END STEP')
    with open(name + '.inp', 'w') as f:
        f.write('\n'.join(L) + '\n')
    return dict(nc=nc, n_shell=len(elems), n_levels=len(levels), n_springs=len(springs), secs=len(secs),
                k=sp, kpy=k_py(phi) if phi else None)


def run(name):
    if os.path.exists(name + '.dat') and 'THE ANALYSIS HAS BEEN COMPLETED' in open(name + '.dat').read():
        return True, 0.0
    t0 = time.time()
    cmd = '"%s" job=%s cpus=%d interactive ask_delete=OFF' % (ABQ, name, NUM_CPUS) if ABQ != 'abaqus' \
        else 'abaqus job=%s cpus=%d interactive ask_delete=OFF' % (name, NUM_CPUS)
    subprocess.call(cmd, shell=True)
    ok = os.path.exists(name + '.dat') and 'THE ANALYSIS HAS BEEN COMPLETED' in open(name + '.dat').read()
    return ok, time.time() - t0


def read_dat(name):
    """Frequencies and effective masses (x, y) per mode from the .dat file."""
    txt = open(name + '.dat').read().splitlines()
    freq, effm = {}, {}
    mode = None
    for i, line in enumerate(txt):
        if 'E I G E N V A L U E    O U T P U T' in line:
            mode = 'eig'
        elif 'P A R T I C I P A T I O N   F A C T O R S' in line:
            mode = 'part'
        elif 'E F F E C T I V E   M A S S' in line:
            mode = 'eff'
        elif mode and line.strip().startswith('TOTAL'):
            mode = None
        parts = line.split()
        if mode and len(parts) >= 4 and parts[0].isdigit():
            n = int(parts[0])
            try:
                vals = [float(v) for v in parts[1:]]
            except ValueError:
                continue
            if mode == 'eig' and n not in freq:
                freq[n] = vals[2]                  # CYCLES/TIME
            elif mode == 'eff' and n not in effm:
                effm[n] = (vals[0], vals[1])
    return freq, effm


def main():
    if not os.path.isdir(WORK_DIR):
        os.makedirs(WORK_DIR)
    os.chdir(WORK_DIR)
    sp = nrel_springs()
    log('Case 19 (S20) soil study. NREL springs: kx %.4e N/mm, kz %.4e N/mm, k_rock %.4e Nmm/rad, k_tors %.4e Nmm/rad'
        % (sp['kx'], sp['kz'], sp['kr'], sp['kt']))
    rows = []
    for (name, found, phi, water) in JOBS:
        if ONLY and name not in ONLY:
            continue
        info = write_input(name, found, phi, water)
        log('%s: %d shells (%d around, %d rings), %d spring sets%s' % (
            name, info['n_shell'], info['nc'], info['n_levels'], info['n_springs'],
            '' if info['kpy'] is None else ', k_py %.1f MPa/m' % info['kpy']))
        ok, wall = run(name)
        if not ok:
            log('    job failed - see %s.dat / .msg' % name)
            continue
        freq, effm = read_dat(name)
        tot = None
        glob = []
        for n in sorted(freq):
            ex, ey = effm.get(n, (0.0, 0.0))
            glob.append((n, freq[n], ex, ey))
        # first global bending mode = first mode with a large effective mass in x or y
        big = max([max(g[2], g[3]) for g in glob]) if glob else 0.0
        f1 = [g for g in glob if max(g[2], g[3]) > 0.05 * big]
        for (n, f, ex, ey) in glob:
            log('    mode %2d: %.4f Hz, effective mass x %.4g t, y %.4g t' % (n, f, ex, ey))
        if f1:
            fa = f1[0][1]
            log('    first bending mode: %.4f Hz (report %.3f Hz: %+.1f %%), %.0f s' % (fa, F_REPORT, 100 * (fa / F_REPORT - 1), wall))
            rows.append((name, found, '' if phi is None else '%g' % phi, 'yes' if water else 'no', info['n_shell'],
                         '%.4f' % fa, '%.4f' % f1[1][1] if len(f1) > 1 else '', '%.2f' % (100 * (fa / F_REPORT - 1))))
        with open('soil_frequencies%s.csv' % (('_' + LOG_SUFFIX) if LOG_SUFFIX else ''), 'w') as f:
            f.write('job,foundation,phi_deg,water,shells,f1_Hz,f2_Hz,f1_vs_report_pct\n')
            for r in rows:
                f.write(','.join(str(x) for x in r) + '\n')
    log('Done.')


if __name__ == '__main__':
    main()
