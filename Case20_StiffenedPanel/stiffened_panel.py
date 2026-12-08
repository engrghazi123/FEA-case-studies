# -*- coding: utf-8 -*-
"""
Case 20 (S22) - STIFFENED PANEL (deck or hull plate with longitudinal stiffeners) in compression: Abaqus GMNIA
(elastic-plastic, large displacement, with imperfections) against DNV-CG-0128 (hand check in dnv_panel_check.py).

MODEL (my picks; four panels, the same as dnv_panel_check.py):
  P1_T250_t15        plate 800 x 15 per stiffener, T 250 x 10 + 100 x 14, span 3000 mm
  P2_T250_t11        thinner plate (11 mm)
  P3_FB200_t15       flat-bar stiffener 200 x 14
  P4_T250_t15_L4500  as P1, span 4500 mm
  S355, f_y = 355 MPa, elastic - perfectly plastic, E = 210 GPa; no residual stresses.
  three stiffeners with a plate width of 3 s; the long edges are mid-way between stiffeners and act as symmetry
  lines (u_y = 0, no rotation about x and z); the ends are transverse frames: plate held vertically (u_z = 0),
  stiffener held sideways (u_y = 0); each end section stays plane but may rotate (simple support): one linear
  equation per end node ties u_x to a reference point at the centroid of the gross section. One end is pushed (Riks).
  All parts are S4R shells (plate, web, flange); web from the plate mid-surface to the flange mid-surface.
IMPERFECTIONS (DNV-CG-0128 Sec.6 [5.4]: not less than s/200 for the plate and l/1000 for the stiffener):
  plate: s/200 x sin(m pi x / l) sin(pi (y - y_stiffener) / s), m = l / s rounded (zero at the stiffeners);
  stiffener: l/1000 x sin(pi x / l) for the whole section (column bow) and l/1000 sideways at the flange (tripping).
  Each panel is run with the column bow towards the plate side (BP) and towards the stiffener side (BS);
  P1 also with a finer mesh (MESH2).
LOAD: an end force F = LPF x f_y x total area (3 (s t + A_s)) on the reference point of one end (Riks), so the load
  proportionality factor LPF is the average stress / f_y. Stop at 22.5 mm end shortening (well after the peak).
RESULT: ultimate average stress = largest LPF x f_y (from the .msg file); curve LPF against end shortening.
RUN (server): run_S22_ALL.bat (abaqus python stiffened_panel.py; no Abaqus/CAE needed). PANEL_ONLY selects jobs.
Results: results_panel/panel_results_<chain>.csv and <job>_curve.csv, run_log_<chain>.txt.  UNITS: mm, N, MPa.
"""
from __future__ import print_function
import os
import math
import subprocess
import time

E_MOD, NU, FY = 210000.0, 0.3, 355.0
PANELS = {   # name: (span l, spacing s, plate t, web hw, web tw, flange bf, flange tf)
    'P1_T250_t15': (3000.0, 800.0, 15.0, 250.0, 10.0, 100.0, 14.0),
    'P2_T250_t11': (3000.0, 800.0, 11.0, 250.0, 10.0, 100.0, 14.0),
    'P3_FB200_t15': (3000.0, 800.0, 15.0, 200.0, 14.0, 0.0, 0.0),
    'P4_T250_t15_L4500': (4500.0, 800.0, 15.0, 250.0, 10.0, 100.0, 14.0),
}
N_STF = 3
JOBS = []
for _p in ('P1_T250_t15', 'P2_T250_t11', 'P3_FB200_t15', 'P4_T250_t15_L4500'):
    for _d in ('BP', 'BS'):
        JOBS.append(('SP_%s_%s' % (_p, _d), _p, _d, 1))
JOBS.append(('SP_P1_T250_t15_BP_MESH2', 'P1_T250_t15', 'BP', 2))
NUM_CPUS = int(os.environ.get('PANEL_CPUS', '2'))
ONLY = [s_.strip() for s_ in os.environ.get('PANEL_ONLY', '').split(',') if s_.strip()]
SUFFIX = os.environ.get('PANEL_LOG', '').strip()
ABQ = os.environ.get('ABQ_CMD', 'abaqus').strip().strip('"')
WORK_DIR = 'results_panel'
U_STOP = 22.5         # mm, Riks stops at this end shortening


def log(msg):
    print(msg)
    with open('run_log%s.txt' % (('_' + SUFFIX) if SUFFIX else ''), 'a') as f:
        f.write(msg + '\n')


def write_input(name, panel, direction, mesh):
    l, s, t, hw, tw, bf, tf = PANELS[panel]
    ny_bay = 16 * mesh                       # plate elements per stiffener spacing
    nx = int(round(l / 50.0)) * mesh         # 50 mm along the span (25 mm for MESH2)
    nweb = 6 * mesh
    nfl = 2 * mesh                           # per flange half
    W = N_STF * s
    hweb = t / 2.0 + hw + (tf / 2.0 if bf > 0 else 0.0)      # web height in the model (mid-surface to mid-surface)
    m_pl = max(1, int(round(l / s)))
    w_pl, w_col = s / 200.0, l / 1000.0
    sgn = -1.0 if direction == 'BP' else 1.0                  # BS: bow towards the stiffeners (+z), BP: towards the plate
    nodes = {}
    nid = [0]

    def node(x, y, z, kind):
        sx = math.sin(math.pi * x / l)
        dz = sgn * w_col * sx
        dy = 0.0
        if kind == 'plate':
            ys = (y - s / 2.0) / s
            dz += w_pl * math.sin(m_pl * math.pi * x / l) * math.sin(math.pi * ys)
        else:
            dy = w_col * (z / hweb) * sx                     # sideways (tripping) imperfection, 0 at the plate
        nid[0] += 1
        nodes[nid[0]] = (x + 0.0, y + dy, z + dz, x, y, z)
        return nid[0]

    xs = [l * i / nx for i in range(nx + 1)]
    ys = [W * j / (N_STF * ny_bay) for j in range(N_STF * ny_bay + 1)]
    P = [[node(x, y, 0.0, 'plate') for y in ys] for x in xs]
    elems = {'PLATE': [], 'WEB': [], 'FLANGE': []}
    for i in range(nx):
        for j in range(len(ys) - 1):
            elems['PLATE'].append((P[i][j], P[i + 1][j], P[i + 1][j + 1], P[i][j + 1]))
    stiff_nodes = []
    for k in range(N_STF):
        jc = k * ny_bay + ny_bay // 2                         # stiffener line at y = s/2 + k s
        yc = ys[jc]
        Wn = [[P[i][jc]] + [node(x, yc, hweb * m / nweb, 'web') for m in range(1, nweb + 1)] for i, x in enumerate(xs)]
        for i in range(nx):
            for m in range(nweb):
                elems['WEB'].append((Wn[i][m], Wn[i + 1][m], Wn[i + 1][m + 1], Wn[i][m + 1]))
        stiff_nodes += [Wn[i][m] for i in (0, nx) for m in range(1, nweb + 1)]
        if bf > 0:
            F = []
            for i, x in enumerate(xs):
                row = []
                for q in range(-nfl, nfl + 1):
                    row.append(Wn[i][-1] if q == 0 else node(x, yc + bf / 2.0 * q / nfl, hweb, 'web'))
                F.append(row)
            for i in range(nx):
                for q in range(2 * nfl):
                    elems['FLANGE'].append((F[i][q], F[i + 1][q], F[i + 1][q + 1], F[i][q + 1]))
            stiff_nodes += [F[i][q] for i in (0, nx) for q in range(2 * nfl + 1) if q != nfl]
    rp0, rp1 = nid[0] + 1, nid[0] + 2
    L_ = []
    A = L_.append
    A('*HEADING')
    A('%s: stiffened panel %s, imperfection %s, mesh x%d' % (name, panel, direction, mesh))
    A('*NODE, NSET=NALL')
    for n, v in nodes.items():
        A('%d, %.5f, %.5f, %.5f' % (n, v[0], v[1], v[2]))
    # reference points at the centroid of the gross section (stiffener + full plate), so the end force has no eccentricity
    As_ = hw * tw + bf * tf
    zc = (hw * tw * (t / 2.0 + hw / 2.0) + bf * tf * (t / 2.0 + hw + tf / 2.0)) / (s * t + As_)
    A('%d, 0., %.4f, %.4f' % (rp0, W / 2.0, zc))
    A('%d, %.4f, %.4f, %.4f' % (rp1, l, W / 2.0, zc))
    eid = 0
    for part in ('PLATE', 'WEB', 'FLANGE'):
        if not elems[part]:
            continue
        A('*ELEMENT, TYPE=S4R, ELSET=%s' % part)
        for e in elems[part]:
            eid += 1
            A('%d, %d, %d, %d, %d' % ((eid,) + e))
    for part, th in (('PLATE', t), ('WEB', tw), ('FLANGE', tf)):
        if elems[part]:
            A('*SHELL SECTION, ELSET=%s, MATERIAL=S355' % part)
            A('%g, 5' % th)
    A('*MATERIAL, NAME=S355')
    A('*ELASTIC')
    A('%g, %g' % (E_MOD, NU))
    A('*PLASTIC')
    A('%g, 0.' % FY)

    def nset(nm, lst):
        A('*NSET, NSET=%s' % nm)
        lst = list(lst)
        for i in range(0, len(lst), 8):
            A(', '.join(str(x) for x in lst[i:i + 8]))
    end0 = [P[0][j] for j in range(len(ys))] + [n for n in stiff_nodes if abs(nodes[n][3]) < 1e-6]
    end1 = [P[nx][j] for j in range(len(ys))] + [n for n in stiff_nodes if abs(nodes[n][3] - l) < 1e-6]
    nset('END0', end0)
    nset('END1', end1)
    nset('PL_END0', [P[0][j] for j in range(len(ys))])
    nset('PL_END1', [P[nx][j] for j in range(len(ys))])
    nset('ST_END', [n for n in stiff_nodes])
    nset('EDGE_Y', [P[i][0] for i in range(nx + 1)] + [P[i][len(ys) - 1] for i in range(nx + 1)])
    nset('RP0', [rp0])
    nset('RP1', [rp1])
    # plane end sections that may rotate about y (simple support): u_x(node) = u_x(RP) + (z_node - zc) rot_y(RP),
    # written as linear equations (a kinematic coupling of u_x alone made the first test run singular)
    for rp, lst in ((rp0, end0), (rp1, end1)):
        for n in lst:
            A('*EQUATION')
            A('3')
            A('%d, 1, 1., %d, 1, -1., %d, 5, %.6g' % (n, rp, rp, -(nodes[n][2] - zc)))
    A('*BOUNDARY')
    A('PL_END0, 3, 3')
    A('PL_END1, 3, 3')
    A('ST_END, 2, 2')
    A('EDGE_Y, 2, 2')
    A('EDGE_Y, 4, 4')
    A('EDGE_Y, 6, 6')
    A('RP0, 1, 4')
    A('RP0, 6, 6')
    A('RP1, 2, 4')
    A('RP1, 6, 6')
    A('*STEP, NAME=PUSH, NLGEOM=YES, INC=200')
    A('*STATIC, RIKS')
    A('0.02, 1.0, 1e-6, 0.05, , %d, 1, %.4f' % (rp1, -U_STOP))
    A('*CLOAD')
    A('RP1, 1, %.6g' % (-FY * N_STF * (s * t + hw * tw + bf * tf)))
    A('*OUTPUT, FIELD, FREQUENCY=10')
    A('*NODE OUTPUT')
    A('U')
    A('*ELEMENT OUTPUT')
    A('S, PEEQ')
    A('*NODE PRINT, NSET=RP1, FREQUENCY=1, SUMMARY=NO, TOTALS=NO')
    A('U1')
    A('*END STEP')
    with open(name + '.inp', 'w') as f:
        f.write('\n'.join(L_) + '\n')
    As = hw * tw + bf * tf
    return dict(n_el=eid, area=N_STF * (s * t + As))


def run(name):
    def done():
        if not os.path.exists(name + '.sta'):
            return False
        s_ = open(name + '.sta').read().upper()
        return 'COMPLETED' in s_ or 'HAS NOT BEEN COMPLETED' in s_
    if done():
        return True, 0.0
    t0 = time.time()
    cmd = '"%s" job=%s cpus=%d interactive ask_delete=OFF' % (ABQ, name, NUM_CPUS) if ABQ != 'abaqus' \
        else 'abaqus job=%s cpus=%d interactive ask_delete=OFF' % (name, NUM_CPUS)
    subprocess.call(cmd, shell=True)
    return os.path.exists(name + '.dat'), time.time() - t0


def read_curve(name):
    """End shortening (U1 of the loaded reference point, .dat *NODE PRINT) and LPF (.msg) at every increment."""
    u = []
    lines = open(name + '.dat').read().splitlines()
    for i, line in enumerate(lines):
        if 'NODE FOOT-' in line and 'U1' in line:
            for nxt in lines[i + 1:i + 6]:
                p = nxt.split()
                if len(p) >= 2 and p[0].isdigit():
                    u.append(float(p[1]))
                    break
    lpf = []
    if os.path.exists(name + '.msg'):
        for line in open(name + '.msg'):
            if 'CURRENT LOAD PROPORTIONALITY FACTOR' in line:
                lpf.append(float(line.split()[-1]))
    n = min(len(u), len(lpf))
    return list(zip(u[-n:] if n else [], lpf[-n:] if n else []))


def main():
    if not os.path.isdir(WORK_DIR):
        os.makedirs(WORK_DIR)
    os.chdir(WORK_DIR)
    rows = []
    for (job, panel, direction, mesh) in JOBS:
        if ONLY and job not in ONLY:
            continue
        info = write_input(job, panel, direction, mesh)
        ok, wall = run(job)
        cur = read_curve(job) if ok else []
        if not cur:
            log('%s: no results - see %s.dat / .msg' % (job, job))
            continue
        sig = [lp * FY for (u, lp) in cur]
        k = sig.index(max(sig))
        clear = k < len(sig) - 3
        log('%s: %d shells, peak average stress %.1f MPa (%.3f f_y) at end shortening %.2f mm, increment %d of %d%s, %.0f s'
            % (job, info['n_el'], sig[k], sig[k] / FY, abs(cur[k][0]), k + 1, len(sig), '' if clear else ' (PEAK NOT CLEAR)', wall))
        with open(job + '_curve.csv', 'w') as f:
            f.write('end_shortening_mm,average_stress_MPa\n')
            for (u, fo), sg in zip(cur, sig):
                f.write('%.5f,%.4f\n' % (abs(u), sg))
        rows.append((job, panel, direction, mesh, info['n_el'], '%.2f' % sig[k], '%.4f' % (sig[k] / FY), 'yes' if clear else 'no'))
        with open('panel_results%s.csv' % (('_' + SUFFIX) if SUFFIX else ''), 'w') as f:
            f.write('job,panel,imperfection,mesh,shells,FE_ultimate_MPa,FE_ultimate_over_fy,peak_clear\n')
            for r in rows:
                f.write(','.join(str(x) for x in r) + '\n')
    log('Done.')


if __name__ == '__main__':
    main()
