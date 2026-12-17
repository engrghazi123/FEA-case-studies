# -*- coding: utf-8 -*-
r"""
L23 - SUBSEA PIPELINE COLLAPSE under outside water pressure: Abaqus Riks (C3D8I solids) against DNV-OS-F101
Sec. 5 D400 (system collapse, eq 5.10-5.14) and against the collapse tests of Xu et al. (2022).

MODEL (the same for every run; my picks unless a source is named):
  quarter of the cross-section (0-90 deg, two symmetry planes) x half the length (symmetry plane z = 0), length of
  the whole model 10 D (as Xu et al. 2022); 4 elements through the wall, 32 around the quarter, 80 along the half length;
  C3D8I (incompatible modes; Xu et al. used C3D8I for thin pipes).
  UNIFORM OVALITY: every node moved radially by w = (f0 D / 4) cos(2 theta), so that (Dmax - Dmin)/D = f0
  (DNV-OS-F101 eq 5.14 definition); major axis on x (theta = 0), minor axis on y (theta = 90 deg).
  ENDS (z = 5 D): "hinged" (Xu et al.): u_x = u_y = 0 on the mid-wall nodes; the end stays plane (one *EQUATION per
  end node to the master node M_END) and M_END carries the end-cap force p pi D^2 / 4 / 4 (closed-end pipe, as in a
  pressure-chamber test). ENDCAP=0 jobs leave this force out.
  LOAD: outside pressure on the outer element faces (*DLOAD ..., P4: face 2-6-7-3 = the outer face with the node
  order used here). Pressure direction is CHECKED in every run: the first Riks increment must move the minor-axis
  point inwards and the 45 deg point inwards (and the LBA eigenvalue must be positive).
RUNS per pipe: LBA (*BUCKLE, p = 1 MPa, same ovalised mesh) and Riks (NLGEOM, elastic-plastic) with the reference
  pressure P_REF = the DNV eq 5.11 value, so the load factor is about 1 at collapse.
  Riks stops when the minor-axis point has moved inwards by 0.02 D (well past the peak) or after 150 increments.
RESULT: collapse pressure = largest load factor x P_REF (from the .msg file); peak must be followed by a load drop.
CHAINS: A = the 11 tests of Xu et al. 2022 (Tables 1-2, Ramberg-Osgood eq 6 of the paper);
        B = DNV sweep, elastic - perfectly plastic (the DNV assumption), D/t 15-45 at f0 = 0.5 % and f0 0.25-2 %
            at D/t = 25 (fy = 450 MPa and E = 207 GPa are my picks for an X65-type steel).
        TEST = R2 only.
RUN: abaqus python pipe_collapse.py (PIPE_CHAIN = TEST / A / B; PIPE_CPUS; ABQ_CMD). Results: results_L23\.
UNITS: mm, N, MPa.
"""
from __future__ import print_function
import os
import sys
import math
import subprocess
import time
import traceback

N_TH, N_CI, N_AX = 4, 32, 80            # elements: through the wall, around the quarter, along the half length
LEN_D = 10.0                            # whole model length / D (set per job in main(), see job_len)
# 15 Dec run 1 (results_L23, all models 10 D long): the plane, round-held ends stiffened the thin pipes (LBA p1/pel
# 1.17 at D/t 35 but 1.41 at D/t 82; CalculiX check R9: 10 D plane end +36 %, 20 D +3.5 %). Run 2 (results_L23b):
# chain A uses the real test length L of each specimen (welded blind flanges = plane, round ends, as modelled);
# chain B (DNV, long pipeline) uses 20 D. Mesh: 80 elements per 5 D of half length.
NU = 0.3
STOP_D = 0.05                           # Riks stops when the minor-axis point moved inwards by this x D
                                        # (15 Dec run 1: 0.02 D stopped R9 (f0 2.4 %) before its peak)
                                        # (TEST R2, 15 Dec: peak at 0.004 D; with 0.15 D the run used all 200 small
                                        # post-peak increments, 405 s; 0.02 D is 5x the peak displacement)
CHAIN = os.environ.get('PIPE_CHAIN', 'TEST').strip().upper()
NUM_CPUS = int(os.environ.get('PIPE_CPUS', '4'))
ABQ = os.environ.get('ABQ_CMD', 'abaqus').strip().strip('"')
SOLVER = os.environ.get('PIPE_SOLVER', 'abaqus').strip().lower()     # 'ccx' = CalculiX pre-check deck (LBA + linear)
WRITE_ONLY = os.environ.get('PIPE_WRITE_ONLY', '0').strip() == '1'
WORK_DIR = os.environ.get('PIPE_WORK', 'results_L23b')
ONLY = [x.strip() for x in os.environ.get('PIPE_ONLY', '').split(',') if x.strip()]    # run only these jobs
MAX_ARC = float(os.environ.get('PIPE_MAXARC', '0.5'))   # largest Riks arc increment (L23c: 0.1 for a finer peak)

# Xu et al. (2022), China Ocean Eng. 36(4) 565-574: Table 1 (material) and Table 2 (specimens)
#  material: E, sigma_0.2, sigma_y (Ramberg-Osgood eq 6), n
XU_MAT = {'SS304': (193000.0, 205.0, 184.5, 7.5), 'Q345': (204700.0, 345.0, 299.6, 12.0)}
#  name: D, t, f0 (%), L (m), material, Pco test (MPa)
XU = [('F1', 325.18, 7.080, 0.532, 7.0, 'Q345', 4.20), ('F2', 356.27, 9.807, 0.338, 7.0, 'Q345', 8.67),
      ('R1', 50.09, 2.100, 0.865, 1.0, 'SS304', 14.39), ('R2', 101.95, 2.910, 0.216, 2.0, 'SS304', 8.55),
      ('R3', 102.34, 2.960, 0.460, 2.0, 'SS304', 7.64), ('R4', 108.24, 2.930, 0.426, 2.0, 'SS304', 6.64),
      ('R5', 89.27, 1.998, 0.472, 1.6, 'SS304', 3.76), ('R6', 168.36, 2.962, 0.607, 2.0, 'SS304', 2.03),
      ('R7', 133.21, 1.998, 0.797, 2.0, 'SS304', 1.21), ('R8', 140.60, 1.963, 0.456, 2.0, 'SS304', 1.10),
      ('R9', 158.70, 1.938, 2.428, 2.0, 'SS304', 0.71)]
EPP_E, EPP_FY, EPP_D = 207000.0, 450.0, 323.9     # chain B (my picks)


def job_list():
    jobs = []      # (job, D, t, f0 [-], material key, E, fy for DNV, Pco test or None, endcap)
    if CHAIN in ('TEST', 'A'):
        for (n, D, t, f0, L, mat, pt) in XU:
            if CHAIN == 'TEST' and n != 'R2':
                continue
            E, s02, sy, nn = XU_MAT[mat]
            jobs.append(('XU_' + n, D, t, f0 / 100.0, mat, E, s02, pt, 1))
        if CHAIN == 'A':
            E, s02, sy, nn = XU_MAT['SS304']
            jobs.append(('XU_R2_NOCAP', 101.95, 2.910, 0.00216, 'SS304', E, s02, 8.55, 0))   # end-cap force left out
    if CHAIN == 'B':
        for dt in (15, 20, 25, 30, 35, 40, 45):
            jobs.append(('EPP_Dt%d_f050' % dt, EPP_D, EPP_D / dt, 0.005, 'EPP', EPP_E, EPP_FY, None, 1))
        for f in (0.25, 1.0, 1.5, 2.0):
            jobs.append(('EPP_Dt25_f%03d' % int(round(f * 100)), EPP_D, EPP_D / 25.0, f / 100.0, 'EPP', EPP_E, EPP_FY,
                         None, 1))
    return jobs


def job_len(job, D):
    """model length / D: Xu tests -> the test length (Table 2), chain B -> 20 D."""
    for (n, D_, t, f0, L, mat, pt) in XU:
        if job in ('XU_' + n, 'XU_%s_NOCAP' % n):
            return L * 1000.0 / D
    return 20.0


def dnv_pc(D, t, f0, E, fy, alpha_fab=1.0):
    """DNV-OS-F101 (2012) eq 5.11-5.14 (read from the standard's page images): (pc - pel)(pc^2 - pp^2) =
    pc pel pp f0 D/t; pel = 2E (t/D)^3 / (1 - nu^2); pp = fy alpha_fab 2t/D; f0 not below 0.005. Solved by bisection
    for the root below min(pel, pp)."""
    f0 = max(f0, 0.005)
    pel = 2.0 * E * (t / D) ** 3 / (1.0 - NU ** 2)
    pp = fy * alpha_fab * 2.0 * t / D
    g = lambda p: (p - pel) * (p * p - pp * pp) - p * pel * pp * f0 * D / t
    lo, hi = 0.0, min(pel, pp)
    for _ in range(200):
        mid = 0.5 * (lo + hi)
        if g(lo) * g(mid) <= 0.0:
            hi = mid
        else:
            lo = mid
    return 0.5 * (lo + hi), pel, pp


def plastic_table(mat, E, fy):
    """True stress - plastic strain. EPP: one line. Ramberg-Osgood (Xu et al. eq 6, engineering values):
    eps = sigma/E [1 + 3/7 (sigma/sigma_y)^(n-1)], converted to true stress / true plastic strain."""
    if mat == 'EPP':
        return [(fy, 0.0)]
    E, s02, sy, n = XU_MAT[mat]
    rows = []
    s = 0.5 * sy
    while True:
        eps = s / E * (1.0 + 3.0 / 7.0 * (s / sy) ** (n - 1.0))
        st, et = s * (1.0 + eps), math.log(1.0 + eps)
        ep = et - st / E
        rows.append((st, ep))
        if ep > 0.10:
            break
        s *= 1.02
    out = [(rows[0][0], 0.0)]                 # first yield point: plastic strain set to zero (it is ~1e-5 here)
    for st, ep in rows[1:]:
        if ep > out[-1][1] + 2e-5 and st > out[-1][0]:
            out.append((st, ep))
    return out


def log(msg):
    print(msg)
    with open('run_log_%s.txt' % CHAIN, 'a') as f:
        f.write(msg + '\n')


def mesh(D, t, f0):
    ro = D / 2.0
    rm = ro - t / 2.0
    lh = LEN_D * D / 2.0
    a = f0 * D / 4.0
    nodes = {}

    def nid(i, j, k):
        return 1 + i + (N_TH + 1) * (j + (N_CI + 1) * k)
    for k in range(N_AX + 1):
        z = lh * k / float(N_AX)
        for j in range(N_CI + 1):
            th = 0.5 * math.pi * j / float(N_CI)
            w = a * math.cos(2.0 * th)
            for i in range(N_TH + 1):
                r = ro - t + t * i / float(N_TH) + w
                x, y = r * math.cos(th), r * math.sin(th)
                if j == N_CI:
                    x = 0.0
                if j == 0:
                    y = 0.0
                nodes[nid(i, j, k)] = (x, y, z)
    elems = {}
    outer = []
    e = 0
    for k in range(N_AX):
        for j in range(N_CI):
            for i in range(N_TH):
                e += 1
                elems[e] = (nid(i, j, k), nid(i + 1, j, k), nid(i + 1, j + 1, k), nid(i, j + 1, k),
                            nid(i, j, k + 1), nid(i + 1, j, k + 1), nid(i + 1, j + 1, k + 1), nid(i, j + 1, k + 1))
                if i == N_TH - 1:
                    outer.append(e)
    m = dict(nodes=nodes, elems=elems, outer=outer, nid=nid, lh=lh, ro=ro, rm=rm, a=a)
    m['n_top'] = nid(N_TH, N_CI, 0)          # outer surface, minor axis (theta = 90), z = 0
    m['n_side'] = nid(N_TH, 0, 0)            # outer surface, major axis (theta = 0), z = 0
    m['n_45'] = nid(N_TH, N_CI // 2, 0)      # outer surface, theta = 45 deg, z = 0
    m['m_end'] = nid(N_TH // 2, N_CI // 2, N_AX)
    return m


def lines_of(ids, per=12):
    ids = list(ids)
    return [', '.join(str(v) for v in ids[k:k + per]) for k in range(0, len(ids), per)]


def write_input(name, D, t, f0, mat, E, fy, p_ref, endcap, mode):
    m = mesh(D, t, f0)
    nid = m['nid']
    L = []
    A = L.append
    A('*HEADING')
    A('L23 pipe collapse %s: D=%g t=%g f0=%g mode=%s' % (name, D, t, f0, mode))
    A('*NODE')
    for n in sorted(m['nodes']):
        x, y, z = m['nodes'][n]
        A('%d, %.6f, %.6f, %.6f' % (n, x, y, z))
    A('*ELEMENT, TYPE=C3D8I, ELSET=PIPE')
    for e in sorted(m['elems']):
        A('%d, %s' % (e, ', '.join(str(v) for v in m['elems'][e])))
    A('*ELSET, ELSET=OUTER')
    L.extend(lines_of(m['outer']))
    sym_x = [nid(i, N_CI, k) for k in range(N_AX + 1) for i in range(N_TH + 1)]    # theta = 90: x = 0 plane
    sym_y = [nid(i, 0, k) for k in range(N_AX + 1) for i in range(N_TH + 1)]       # theta = 0: y = 0 plane
    sym_z = [nid(i, j, 0) for j in range(N_CI + 1) for i in range(N_TH + 1)]       # z = 0 plane
    end_mid = [nid(N_TH // 2, j, N_AX) for j in range(N_CI + 1)]
    end_all = [nid(i, j, N_AX) for j in range(N_CI + 1) for i in range(N_TH + 1)]
    ring = [nid(N_TH, j, 0) for j in range(N_CI + 1)]
    for nm, ids in (('SYMX', sym_x), ('SYMY', sym_y), ('SYMZ', sym_z), ('ENDMID', end_mid), ('RING0', ring),
                    ('NMON', [m['n_top'], m['n_side'], m['n_45'], m['m_end']])):
        A('*NSET, NSET=%s' % nm)
        L.extend(lines_of(ids))
    A('*SOLID SECTION, ELSET=PIPE, MATERIAL=STEEL')
    A('*MATERIAL, NAME=STEEL')
    A('*ELASTIC')
    A('%g, %g' % (E, NU))
    if mode == 'RIKS':
        A('*PLASTIC')
        for st, ep in plastic_table(mat, E, fy):
            A('%.4f, %.6e' % (st, ep))
    A('*BOUNDARY')
    A('SYMX, 1, 1')
    A('SYMY, 2, 2')
    A('SYMZ, 3, 3')
    A('ENDMID, 1, 2')
    A('*EQUATION')                       # plane end: u_z(node) - u_z(M_END) = 0
    for n in end_all:
        if n == m['m_end']:
            continue
        A('2')
        A('%d, 3, 1., %d, 3, -1.' % (n, m['m_end']))
    if mode == 'LBA':
        A('*STEP')
        A('*BUCKLE')
        A('4' if SOLVER == 'ccx' else '4, , 20, 300')
        p = 1.0
    elif mode == 'LIN':                  # CalculiX pre-check only: linear step, direction of the pressure
        A('*STEP')
        A('*STATIC')
        p = 1.0
    else:
        A('*STEP, NAME=RIKS, NLGEOM=YES, INC=150')
        A('*STATIC, RIKS')
        # initial arc, total arc, min arc, max arc, max LPF, node, dof, value (stop: minor axis moved in by STOP_D x D)
        A('0.05, 1.0, 1e-7, %g, 2.5, %d, 2, %.4f' % (MAX_ARC, m['n_top'], -STOP_D * D))
        p = p_ref
    A('*DLOAD')                          # outside pressure on the outer faces (face 4 = nodes 2-6-7-3, outer radius)
    A('OUTER, P4, %.6g' % p)
    if endcap:
        A('*CLOAD')                      # end-cap force of the quarter model, compression (towards z = 0)
        A('%d, 3, %.6g' % (m['m_end'], -p * math.pi * D * D / 16.0))
    if SOLVER == 'ccx':
        A('*NODE PRINT, NSET=NMON')
        A('U')
        A('*NODE FILE')
        A('U')
    else:
        A('*NODE PRINT, NSET=NMON, FREQUENCY=1')
        A('U')
        if mode == 'LBA':
            A('*OUTPUT, FIELD')
            A('*NODE OUTPUT')
            A('U')
        else:
            A('*OUTPUT, FIELD, FREQUENCY=5')
            A('*NODE OUTPUT')
            A('U')
            A('*ELEMENT OUTPUT')
            A('S, PEEQ')
            A('*OUTPUT, HISTORY, FREQUENCY=1')
            A('*NODE OUTPUT, NSET=NMON')
            A('U')
    A('*END STEP')
    with open(name + '.inp', 'w') as f:
        f.write('\n'.join(L) + '\n')
    return m


def run(name):
    def done():
        if not os.path.exists(name + '.sta'):
            return False
        s = open(name + '.sta').read().upper()
        return 'COMPLETED' in s or 'HAS NOT BEEN COMPLETED' in s
    if done():
        log('    %s: .sta already shows an end - not run again (move the old files aside to re-run)' % name)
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


def first_disp(name, nodes):
    """U1, U2 of the monitored nodes in the FIRST printed increment of the .dat (*NODE PRINT)."""
    out = {}
    on = False
    for line in open(name + '.dat'):
        if 'NODE FOOT-' in line and 'U1' in line:
            on = True
            continue
        if on:
            p = line.split()
            if len(p) >= 4 and p[0].isdigit() and int(p[0]) in nodes:
                out[int(p[0])] = (float(p[1]), float(p[2]), float(p[3]))
                if len(out) == len(nodes):
                    return out
            elif out and ('MAXIMUM' in line or 'MINIMUM' in line):
                return out
    return out


def odb_export(name, m, lpf, p_ref):
    """Ring shape (outer surface, z = 0) at the field frame nearest the peak and at the last frame, and the load-path
    curve (pressure vs minor-axis displacement) from the history output. Written to <job>_ring.csv / <job>_curve.csv."""
    try:
        from odbAccess import openOdb
        odb = openOdb(name + '.odb', readOnly=True)
        st = odb.steps['RIKS']
        reg = None
        for k in st.historyRegions.keys():
            if k.endswith('.%d' % m['n_top']):
                reg = st.historyRegions[k]
        u2 = [v for (tt, v) in reg.historyOutputs['U2'].data] if reg is not None else []
        with open(name + '_curve.csv', 'w') as f:
            f.write('increment,p_MPa,u2_minor_axis_mm\n')
            for k in range(min(len(u2) - 1, len(lpf))):
                f.write('%d,%.5f,%.5f\n' % (k + 1, lpf[k] * p_ref, u2[k + 1]))
        ring = [m['nid'](N_TH, j, 0) for j in range(N_CI + 1)]
        inst = odb.rootAssembly.instances[odb.rootAssembly.instances.keys()[0]]
        nfr = len(st.frames)
        kpk = lpf.index(max(lpf)) + 1 if lpf else nfr - 1
        best, bd = nfr - 1, 1e9
        for k in range(nfr):
            fr = st.frames[k]
            d = abs(fr.incrementNumber - kpk)
            if d < bd:
                best, bd = k, d
        with open(name + '_ring.csv', 'w') as f:
            f.write('frame,increment,node,x0,y0,ux,uy\n')
            for k in (best, nfr - 1):
                fr = st.frames[k]
                fo = fr.fieldOutputs['U']
                for n in ring:
                    v = fo.getSubset(region=inst.getNodeFromLabel(n)).values[0].data
                    x0, y0, z0 = m['nodes'][n]
                    f.write('%d,%d,%d,%.5f,%.5f,%.5f,%.5f\n' % (k, fr.incrementNumber, n, x0, y0, v[0], v[1]))
        odb.close()
    except Exception:
        log('    %s: odb export failed:\n%s' % (name, traceback.format_exc()))


def main():
    if not os.path.isdir(WORK_DIR):
        os.makedirs(WORK_DIR)
    os.chdir(WORK_DIR)
    log('L23 pipe collapse, chain %s, %s, %d CPUs, solver %s' % (CHAIN, time.strftime('%Y-%m-%d %H:%M'), NUM_CPUS, ABQ))
    res = 'L23_results_%s.csv' % CHAIN
    rows = []
    for (job, D, t, f0, mat, E, fy, ptest, endcap) in job_list():
        if ONLY and job not in ONLY:
            continue
        pc, pel, pp = dnv_pc(D, t, f0, E, fy)
        globals()['LEN_D'] = job_len(job, D)
        globals()['N_AX'] = int(round(80 * LEN_D / 10.0))
        log('%s: D %.2f t %.3f D/t %.2f f0 %.3f %%, %s; DNV eq 5.11 pc %.4f MPa (pel %.4f, pp %.4f)%s'
            % (job, D, t, D / t, 100 * f0, mat, pc, pel, pp, '' if endcap else ', NO end-cap force'))
        log('    model length %.1f D (%.0f mm), %d x %d x %d elements' % (LEN_D, LEN_D * D, N_TH, N_CI, N_AX))
        lba = 'LBA_' + job
        m = write_input(lba, D, t, f0, mat, E, fy, 1.0, endcap, 'LBA')
        write_input(job, D, t, f0, mat, E, fy, pc, endcap, 'RIKS')
        if WRITE_ONLY:
            for jn in (lba, job):
                cmd = '"%s" job=%s datacheck interactive ask_delete=OFF' % (ABQ, jn) if ABQ != 'abaqus' \
                    else 'abaqus job=%s datacheck interactive ask_delete=OFF' % jn
                subprocess.call(cmd, shell=True)
            log('    inputs written + datacheck only')
            continue
        ok, w = run(lba)
        ev = lba_eigen(lba) if ok else []
        if not ev:
            log('    LBA failed - see %s.dat / .msg' % lba)
            continue
        ev_ok = ev[0] > 0.0
        log('    LBA eigenvalues (MPa): %s  -> p1/pel = %.3f, sign %s, %.0f s'
            % (', '.join('%.4f' % e for e in ev[:4]), ev[0] / pel, 'OK (positive)' if ev_ok else 'WRONG (negative)', w))
        ok, w = run(job)
        lpf = riks_lpf(job)
        if not lpf:
            log('    %s: no Riks increments - see %s.dat / .msg' % (job, job))
            continue
        fd = first_disp(job, [m['n_top'], m['n_side'], m['n_45']])
        try:
            u_top = fd[m['n_top']][1]
            u_side = fd[m['n_side']][0]
            u45 = (fd[m['n_45']][0] + fd[m['n_45']][1]) / math.sqrt(2.0)
            dir_ok = u_top < 0.0 and u45 < 0.0
            dtxt = 'minor axis %.3e, 45 deg %.3e (radial), major axis %.3e mm -> %s' % (
                u_top, u45, u_side, 'INWARD, OK' if dir_ok else 'NOT INWARD - pressure sign WRONG')
        except KeyError:
            dir_ok, dtxt = False, 'first-increment displacements not found in the .dat'
        pmax = max(lpf)
        k = lpf.index(pmax)
        peak_clear = k < len(lpf) - 3 and lpf[-1] < 0.98 * pmax
        p_fe = pmax * pc
        log('    first increment: %s' % dtxt)
        log('    Riks: collapse %.4f MPa (LPF %.4f x %.4f) at increment %d of %d%s, %.0f s; FE / DNV = %.3f%s'
            % (p_fe, pmax, pc, k + 1, len(lpf), '' if peak_clear else ' (PEAK NOT CLEAR - check)', w, p_fe / pc,
               (', FE / test = %.3f' % (p_fe / ptest)) if ptest else ''))
        odb_export(job, m, lpf, pc)
        rows.append([job, '%.2f' % D, '%.3f' % t, '%.2f' % (D / t), '%.3f' % (100 * f0), mat, endcap,
                     '%.4f' % pel, '%.4f' % pp, '%.4f' % pc, '%.4f' % ev[0], 'yes' if ev_ok else 'no',
                     'yes' if dir_ok else 'no', '%.4f' % p_fe, 'yes' if peak_clear else 'no', len(lpf),
                     '' if ptest is None else '%.2f' % ptest])
        with open(res, 'w') as f:
            f.write('job,D_mm,t_mm,D_t,f0_pct,material,endcap,pel_MPa,pp_MPa,pc_DNV_MPa,LBA_p1_MPa,LBA_positive,'
                    'pressure_inward,pc_FE_MPa,peak_clear,increments,pc_test_MPa\n')
            for r_ in rows:
                f.write(','.join(str(x) for x in r_) + '\n')
    log('Done (chain %s).' % CHAIN)


if __name__ == '__main__':
    main()
