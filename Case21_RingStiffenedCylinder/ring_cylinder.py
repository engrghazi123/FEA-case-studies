# -*- coding: utf-8 -*-
"""
Case 21 (S23) - RING-STIFFENED CYLINDER under outside water pressure (a spar or column of a floater, a subsea tank):
Abaqus LBA + GMNIA against DNVGL-RP-C202 (hand check in dnv_ring_check.py).

MODEL (my picks; the same cylinder for all runs):
  shell: mid-surface radius 4000 mm, t = 20 mm, length 12 m between two rigid bulkheads; S355 (f_y = 355 MPa,
  elastic - perfectly plastic, E = 210 GPa, nu = 0.3);
  rings inside the shell (the same four ring designs as dnv_ring_check.py):
    FLAT_180x20  flat bar 180 x 20, spacing 1000 mm   (light ring: panel ring buckling governs in DNV)
    TEE_300      T 300 x 15 + 150 x 20, spacing 1000  (shell buckling between rings governs)
    TEE_450      T 450 x 18 + 220 x 30, spacing 1000  (heavy ring: shell buckling governs)
    TEE_300_L750 T 300 as above, spacing 750 mm
  all parts are S4R shells (shell, ring web, ring flange), full 360 deg and full length;
  load: outside pressure p on the shell + the end-cap force p pi r^2 on the end at z = L (closed ends, hydrostatic);
  ends: radial and circumferential displacement held (rigid bulkheads), axial held at z = 0.
RUNS per ring design: LBA (*BUCKLE, p = 1 MPa) and GMNIA (Riks, elastic-plastic, large displacement) with the first
  LBA mode as the imperfection, amplitude 0.005 r = 20 mm (= the DNV ring out-of-roundness delta_0, Eq. 3.5.13; for
  a shell mode it is about the EN 1993-1-6 class B dimple, my pick). One amplitude check: TEE_300 with 10 mm.
  S24 (8 Dec): an OVAL imperfection w = 20 mm cos(2 theta) sin(pi z / L) for FLAT_180x20 and TEE_300 (the shape the DNV
  panel ring check assumes), and TEE_300 with a 5 mm dimple.
RESULT: the collapse pressure = the largest load factor of the Riks run (reference pressure 1 MPa), from the .msg file.
RUN (server): run_S23_ALL.bat (abaqus python ring_cylinder.py; no Abaqus/CAE needed). RING_ONLY selects jobs.
Results: results_ring/ring_results_<chain>.csv, run_log_<chain>.txt.   UNITS: mm, N, MPa, tonne.
"""
from __future__ import print_function
import os
import math
import subprocess
import time

E_MOD, NU, FY = 210000.0, 0.3, 355.0
R, T, L = 4000.0, 20.0, 12000.0
N_THETA = 336                      # elements around (75 mm at the shell)
EL_AX = 62.5                       # target element length along the axis
N_WEB, N_FLANGE = 4, 2             # elements across the ring web and across the flange
P_REF = 1.0                        # MPa
AMP = 0.005 * R                    # imperfection amplitude, mm
RINGS = {   # name: (spacing, hw, tw, bf, tf)
    'FLAT_180x20': (1000.0, 180.0, 20.0, 0.0, 0.0),
    'TEE_300': (1000.0, 300.0, 15.0, 150.0, 20.0),
    'TEE_450': (1000.0, 450.0, 18.0, 220.0, 30.0),
    'TEE_300_L750': (750.0, 300.0, 15.0, 150.0, 20.0),
}
# (job, ring, amplitude mm, imperfection shape): 'LBA' = first LBA mode (a dimple between the rings),
# 'OVAL' = the whole cylinder slightly oval, w = amp cos(2 theta) sin(pi z / L) (the DNV ring out-of-roundness delta_0)
JOBS = [('RC_%s' % k, k, AMP, 'LBA') for k in ('FLAT_180x20', 'TEE_300', 'TEE_450', 'TEE_300_L750')] + \
       [('RC_TEE_300_A10', 'TEE_300', 10.0, 'LBA'),
        ('RC_FLAT_180x20_OVAL20', 'FLAT_180x20', AMP, 'OVAL'),      # S24 (8 Dec): tests the DNV panel ring check
        ('RC_TEE_300_OVAL20', 'TEE_300', AMP, 'OVAL'),              # S24: the strong ring with the same oval shape
        ('RC_TEE_300_A5', 'TEE_300', 5.0, 'LBA'),                    # S24: smaller dimple
        ('RC_TEE_300_MID20', 'TEE_300', AMP, 'MIDBAY')]              # L20 (10 Dec): the same dimple moved to a middle bay
# 'MIDBAY' = the shell part of the first LBA mode, taken from the bay where it is largest (a bay next to an end) and
# moved, row by row, to the middle bay MID_BAY (z 5000-6000 mm for 1 m ring spacing); all other bays stay perfect.
# The mode is read from an existing LBA result (RING_LBA_ODB, default: the S26 run of the same model, plane end).
MID_BAY = int(os.environ.get('RING_MID_BAY', '5'))
LBA_ODB = os.environ.get('RING_LBA_ODB', os.path.join('..', '..', 'S26_Case21_PlaneEnd_Rest', 'results_ring',
                                                      'LBA_TEE_300.odb'))
WRITE_ONLY = os.environ.get('RING_WRITE_ONLY', '0').strip() == '1'   # TEST: write the input + datacheck only
NUM_CPUS = int(os.environ.get('RING_CPUS', '4'))
# S25 (8 Dec): in S23/S24 every node of the loaded end (z = L) carried its own end-cap force and could move along the axis
# on its own; the pictures showed that the buckle and the collapse then always started in the bay next to that end.
# RING_PLANE_END=1 keeps that end plane (rigid bulkhead) with one reference point that carries the whole end-cap force.
PLANE_END = os.environ.get('RING_PLANE_END', '0').strip() == '1'
ONLY = [s.strip() for s in os.environ.get('RING_ONLY', '').split(',') if s.strip()]
SUFFIX = os.environ.get('RING_LOG', '').strip()
ABQ = os.environ.get('ABQ_CMD', 'abaqus').strip().strip('"')
WORK_DIR = 'results_ring'


def log(msg):
    print(msg)
    with open('run_log%s.txt' % (('_' + SUFFIX) if SUFFIX else ''), 'a') as f:
        f.write(msg + '\n')


def build(ring):
    l, hw, tw, bf, tf = RINGS[ring]
    nbay = int(round(L / l))
    n_ax_bay = int(math.ceil(l / EL_AX))
    if bf > 0:
        n_ax_bay += n_ax_bay % 2                     # even: the ring sits on a node row, flange nodes at +-bf/2 are separate
    zs = [L * i / (nbay * n_ax_bay) for i in range(nbay * n_ax_bay + 1)]
    ring_rows = [k * n_ax_bay for k in range(1, nbay)]          # rings at l, 2l, ..., L - l
    nt = N_THETA
    nodes, elems = [], []
    nid = lambda i, j: i * nt + (j % nt) + 1            # shell node: row i (z), column j (theta)
    for i, z in enumerate(zs):
        for j in range(nt):
            a = 2 * math.pi * j / nt
            nodes.append((nid(i, j), R * math.cos(a), R * math.sin(a), z))
    for i in range(len(zs) - 1):
        for j in range(nt):
            elems.append(('SHELL', nid(i, j), nid(i, j + 1), nid(i + 1, j + 1), nid(i + 1, j)))
    nxt = len(nodes) + 1
    r_in = R - T / 2.0 - hw - (tf / 2.0 if bf > 0 else 0.0)   # web inner edge (= flange mid-surface for a T)
    for k, ir in enumerate(ring_rows):
        z = zs[ir]
        web = [[nid(ir, j) for j in range(nt)]]
        for m in range(1, N_WEB + 1):
            rr = R + (r_in - R) * m / N_WEB
            row = []
            for j in range(nt):
                a = 2 * math.pi * j / nt
                nodes.append((nxt, rr * math.cos(a), rr * math.sin(a), z))
                row.append(nxt)
                nxt += 1
            web.append(row)
        for m in range(N_WEB):
            for j in range(nt):
                elems.append(('WEB', web[m][j], web[m + 1][j], web[m + 1][(j + 1) % nt], web[m][(j + 1) % nt]))
        if bf > 0:
            rows = []
            for s in range(-N_FLANGE // 2, N_FLANGE // 2 + 1):
                if s == 0:
                    rows.append(web[-1])
                    continue
                zz = z + bf / 2.0 * s / (N_FLANGE // 2)
                row = []
                for j in range(nt):
                    a = 2 * math.pi * j / nt
                    nodes.append((nxt, r_in * math.cos(a), r_in * math.sin(a), zz))
                    row.append(nxt)
                    nxt += 1
                rows.append(row)
            for m in range(len(rows) - 1):
                for j in range(nt):
                    elems.append(('FLANGE', rows[m][j], rows[m][(j + 1) % nt], rows[m + 1][(j + 1) % nt], rows[m + 1][j]))
    return dict(nodes=nodes, elems=elems, zs=zs, nt=nt, nbay=nbay, n_ax_bay=n_ax_bay, nid=nid, ring=RINGS[ring])


def write_input(name, ring, mode, amp=0.0, lba_job=None, shape='LBA'):
    m = build(ring)
    if mode == 'GMNIA' and shape == 'OVAL':        # move every node radially (shell and rings together)
        moved = []
        for (n, x, y, z) in m['nodes']:
            a = math.atan2(y, x)
            w = amp * math.cos(2.0 * a) * math.sin(math.pi * z / L)
            moved.append((n, x + w * math.cos(a), y + w * math.sin(a), z))
        m['nodes'] = moved
    if mode == 'GMNIA' and shape == 'MIDBAY':
        m['nodes'] = midbay_dimple(m, amp)
    l, hw, tw, bf, tf = m['ring']
    nt, zs, nid = m['nt'], m['zs'], m['nid']
    Lines = []
    A = Lines.append
    A('*HEADING')
    A('%s: ring-stiffened cylinder r %g t %g L %g, ring %s, %s' % (name, R, T, L, ring, mode))
    A('*NODE, NSET=NALL')
    for (n, x, y, z) in m['nodes']:
        A('%d, %.5f, %.5f, %.5f' % (n, x, y, z))
    rp = max(n for (n, x, y, z) in m['nodes']) + 1          # reference point of the loaded end (bulkhead)
    if PLANE_END:
        A('*NODE, NSET=RP_END1')
        A('%d, 0., 0., %.5f' % (rp, L))
    for part in ('SHELL', 'WEB', 'FLANGE'):
        es = [e for e in m['elems'] if e[0] == part]
        if not es:
            continue
        A('*ELEMENT, TYPE=S4R, ELSET=%s' % part)
        for k, e in enumerate(m['elems']):
            if e[0] == part:
                A('%d, %d, %d, %d, %d' % (k + 1, e[1], e[2], e[3], e[4]))
    for part, th in (('SHELL', T), ('WEB', tw), ('FLANGE', tf)):
        if part == 'FLANGE' and bf <= 0:
            continue
        A('*SHELL SECTION, ELSET=%s, MATERIAL=S355' % part)
        A('%g, 5' % th)
    A('*MATERIAL, NAME=S355')
    A('*ELASTIC')
    A('%g, %g' % (E_MOD, NU))
    if mode == 'GMNIA':
        A('*PLASTIC')
        A('%g, 0.' % FY)
    A('*DENSITY')
    A('7.85e-9')
    last = len(zs) - 1
    A('*NSET, NSET=END0')
    Lines.extend(', '.join(str(nid(0, j)) for j in range(k, min(k + 8, nt))) for k in range(0, nt, 8))
    A('*NSET, NSET=END1')
    Lines.extend(', '.join(str(nid(last, j)) for j in range(k, min(k + 8, nt))) for k in range(0, nt, 8))
    A('*BOUNDARY')
    A('END0, 1, 3')
    A('END1, 1, 2')
    if PLANE_END:                                      # S25: the loaded end stays plane (rigid bulkhead), one
        A('*EQUATION')                                 # equation per end node: u_z(node) - u_z(RP) = 0
        for j in range(nt):
            A('2')
            A('%d, 3, 1., %d, 3, -1.' % (nid(last, j), rp))
    if mode == 'GMNIA' and shape == 'LBA':
        A('*IMPERFECTION, FILE=%s, STEP=1' % lba_job)
        A('1, %g' % amp)
    fz = -P_REF * math.pi * R * R / nt                    # end-cap force per node at z = L (compression)
    fz_total = -P_REF * math.pi * R * R                   # S25: the whole end-cap force on the reference point
    if mode == 'LBA':
        A('*STEP, NAME=LBA')
        A('*BUCKLE')
        A('6, , 30, 400')
    else:
        A('*STEP, NAME=RIKS, NLGEOM=YES, INC=80')
        A('*STATIC, RIKS')
        A('0.05, 1.0, 1e-6, 0.1, 2.5')
    A('*DLOAD')                                        # element-set pressure (*DSLOAD would need a surface)
    # sign: with this element node order a positive P pushed the shell OUTWARDS in the first test (7 Dec:
    # all LBA eigenvalues negative, first Riks increments moved outwards);
    # outside water pressure therefore needs a negative P
    A('SHELL, P, %g' % (-P_REF))
    A('*CLOAD')
    if PLANE_END:
        A('RP_END1, 3, %.6g' % fz_total)
    else:
        A('END1, 3, %.6g' % fz)
    if mode == 'LBA':
        A('*NODE FILE')
        A('U')
    A('*OUTPUT, FIELD, FREQUENCY=10')
    A('*NODE OUTPUT')
    A('U')
    A('*ELEMENT OUTPUT')
    A('S, PEEQ' if mode == 'GMNIA' else 'S')
    A('*END STEP')
    with open(name + '.inp', 'w') as f:
        f.write('\n'.join(Lines) + '\n')
    return dict(n_el=len(m['elems']), nbay=m['nbay'], n_ax_bay=m['n_ax_bay'])


def midbay_dimple(m, amp):
    """radial dimple = shell part of LBA mode 1 of the bay where it is largest, moved to bay MID_BAY"""
    from odbAccess import openOdb
    nt, nab, nbay = m['nt'], m['n_ax_bay'], m['nbay']
    path = os.path.abspath(LBA_ODB)
    odb = openOdb(path, readOnly=True)
    try:
        st = odb.steps[list(odb.steps.keys())[0]]
        fr = st.frames[1]                                  # frame 0 = base state, frame 1 = mode 1
        w = {}
        for v in fr.fieldOutputs['U'].values:
            w[v.nodeLabel] = v.data
        log('    MIDBAY: mode 1 read from %s (%s, %d nodes)' % (path, fr.description, len(w)))
    finally:
        odb.close()
    xyz = dict((n, (x, y, z)) for (n, x, y, z) in m['nodes'])
    def radial(n):
        x, y, z = xyz[n]
        u = w.get(n, (0.0, 0.0, 0.0))
        r = math.sqrt(x * x + y * y)
        return (u[0] * x + u[1] * y) / r
    nid = m['nid']
    best, src = -1.0, 0
    for k in range(nbay):
        mx = max(abs(radial(nid(i, j))) for i in range(k * nab + 1, (k + 1) * nab) for j in range(0, nt, 4))
        if mx > best:
            best, src = mx, k
    if src == MID_BAY:
        raise RuntimeError('mode 1 is already largest in the middle bay %d' % src)
    sh = (MID_BAY - src) * nab
    peak = max(abs(radial(nid(i, j))) for i in range(src * nab + 1, (src + 1) * nab) for j in range(nt))
    moved, count = [], 0
    rows = set(range(MID_BAY * nab + 1, (MID_BAY + 1) * nab))      # rows strictly between the two rings
    lab = dict(((i * nt + j + 1), (i, j)) for i in rows for j in range(nt))
    for (n, x, y, z) in m['nodes']:
        if n in lab:
            i, j = lab[n]
            d = amp * radial(nid(i - sh, j)) / peak
            a = math.atan2(y, x)
            moved.append((n, x + d * math.cos(a), y + d * math.sin(a), z))
            count += 1
        else:
            moved.append((n, x, y, z))
    log('    MIDBAY: mode 1 largest in bay %d (z %.0f-%.0f mm); copied to bay %d (z %.0f-%.0f mm), %d shell nodes moved, '
        'largest radial offset %.2f mm' % (src, m['zs'][src * nab], m['zs'][(src + 1) * nab], MID_BAY,
                                          m['zs'][MID_BAY * nab], m['zs'][(MID_BAY + 1) * nab], count, amp))
    return moved


def run(name):
    def done():
        if not os.path.exists(name + '.sta'):
            return False
        s = open(name + '.sta').read().upper()
        return 'COMPLETED' in s or 'HAS NOT BEEN COMPLETED' in s
    if done():
        return True, 0.0
    t0 = time.time()
    cmd = '"%s" job=%s cpus=%d interactive ask_delete=OFF' % (ABQ, name, NUM_CPUS) if ABQ != 'abaqus' \
        else 'abaqus job=%s cpus=%d interactive ask_delete=OFF' % (name, NUM_CPUS)
    subprocess.call(cmd, shell=True)
    return os.path.exists(name + '.dat'), time.time() - t0


def lba_eigen(name):
    vals = []
    on = False
    for line in open(name + '.dat'):
        if 'MODE NO' in line and 'EIGENVALUE' in line:
            on = True
            continue
        if on:
            p = line.split()
            if len(p) == 2 and p[0].isdigit():
                vals.append(float(p[1]))
            elif vals and not line.strip():
                break
    return vals


def riks_lpf(name):
    v = []
    if os.path.exists(name + '.msg'):
        for line in open(name + '.msg'):
            if 'CURRENT LOAD PROPORTIONALITY FACTOR' in line:
                v.append(float(line.split()[-1]))
    return v


def main():
    if not os.path.isdir(WORK_DIR):
        os.makedirs(WORK_DIR)
    os.chdir(WORK_DIR)
    rows = []
    for (job, ring, amp, shape) in JOBS:
        if ONLY and job not in ONLY:
            continue
        lba = 'LBA_' + ring
        if shape == 'LBA' and not WRITE_ONLY:
            info = write_input(lba, ring, 'LBA')
            ok, w = run(lba)
            ev = lba_eigen(lba) if ok else []
            log('%s: %d shells (%d bays, %d elements per bay); LBA eigenvalues (MPa): %s, %.0f s'
                % (lba, info['n_el'], info['nbay'], info['n_ax_bay'], ', '.join('%.4f' % e for e in ev[:4]), w))
            if not ev:
                log('    LBA failed - see %s.dat / .msg' % lba)
                continue
        else:
            ev = [float('nan')]
        write_input(job, ring, 'GMNIA', amp, lba, shape)
        if WRITE_ONLY:
            cmd = '"%s" job=%s datacheck interactive ask_delete=OFF' % (ABQ, job) if ABQ != 'abaqus' \
                else 'abaqus job=%s datacheck interactive ask_delete=OFF' % job
            subprocess.call(cmd, shell=True)
            log('    %s: input written and datacheck run (TEST) - see %s.dat' % (job, job))
            continue
        ok, w = run(job)
        lpf = riks_lpf(job)
        if not lpf:
            log('    %s: no Riks increments - see %s.dat / .msg' % (job, job))
            continue
        pmax = max(lpf)
        k = lpf.index(pmax)
        peak_clear = k < len(lpf) - 3 and lpf[-1] < 0.98 * pmax     # a real peak: the load must drop afterwards (S24: a stall
                                                                    # at a constant load is not a peak)
        log('    %s (imperfection %s %g mm): collapse pressure %.4f MPa at increment %d of %d%s, %.0f s'
            % (job, shape, amp, pmax, k + 1, len(lpf), '' if peak_clear else ' (PEAK NOT CLEAR - check)', w))
        rows.append((job, ring, shape, amp, '%.4f' % ev[0], '%.4f' % pmax, 'yes' if peak_clear else 'no', len(lpf)))
        with open('ring_results%s.csv' % (('_' + SUFFIX) if SUFFIX else ''), 'w') as f:
            f.write('job,ring,imperfection_shape,imperfection_mm,LBA_p1_MPa,GMNIA_collapse_MPa,peak_clear,increments\n')
            for r_ in rows:
                f.write(','.join(str(x) for x in r_) + '\n')
    log('Done.')


if __name__ == '__main__':
    main()
