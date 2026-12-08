# -*- coding: utf-8 -*-
"""
Case 22 (S21) - THERMAL SHOCK in a thick steel pipe: transient temperature and thermal stress after a sudden cold-water
shock on the inside, Abaqus/Standard (coupled temperature-displacement), against the exact solution.

PROBLEM (all values are my picks for a hot feed-water pipe; constant properties, elastic steel as in an ASME / EN 13445
elastic stress analysis):
  inner radius a = 150 mm, wall 40 mm (outer radius b = 190 mm), long pipe with free ends;
  steel: E = 200 GPa, nu = 0.3, alpha = 12.5e-6 /K, k = 45 W/(m K), rho = 7850 kg/m^3, c = 480 J/(kg K);
  the whole pipe is at 300 C; at t = 0 the inside surface drops to 20 C at once (very large heat transfer, the
  upper bound of a cold-water shock), the outside is insulated. Run to 600 s (about 4.5 x the wall time b-a)^2/kappa).
MODEL: axisymmetric strip of the wall (CAX4T, radial mesh refined at the inside, one element high); bottom edge held
  in z, top edge kept plane (one *EQUATION per node): a long pipe with free ends (no axial force).
CHECKS: (0) SHOCK_N120_DT: the same mesh with 10 x smaller time increments (DELTMX 5 K, at most 0.2 s);
  (1) exact transient temperature in a hollow cylinder (Bessel-function series) and the exact thermal stresses
  for that temperature (Timoshenko & Goodier), in exact_thermal_shock.py; (2) the limit at t -> 0 at the inside
  surface: sigma_hoop = sigma_axial = E alpha dT / (1 - nu) = 1000 MPa; (3) two radial meshes (60 and 120 elements).
RUN (server): run_S21_ALL.bat  (abaqus python thermal_shock_pipe.py; no Abaqus/CAE needed). Seconds to minutes per job.
Results: results_shock/<job>_fields.csv (T and stresses through the wall at each output time), run_log.txt.
UNITS: mm, N, tonne, s, MPa, K (C).  Thermal units in this system: k in N/(s K) (= W/(m K)), c in mJ/(t K) = 1e6 x J/(kg K).
"""
from __future__ import print_function
import os
import math
import subprocess
import time

A_IN, B_OUT = 150.0, 190.0
E_MOD, NU, ALPHA = 200000.0, 0.3, 12.5e-6
K_COND = 45.0                 # W/(m K) = N/(s K)
RHO = 7.85e-9                 # t/mm^3
C_HEAT = 480.0 * 1.0e6        # J/(kg K) -> mJ/(t K) = N mm/(t K)
T0, TS = 300.0, 20.0
T_END = 600.0
OUT_TIMES = [0.1, 0.2, 0.5, 1.0, 2.0, 5.0, 10.0, 20.0, 50.0, 100.0, 200.0, 400.0, 600.0]
H_STRIP = 0.5                 # mm, height of the strip
JOBS = [('SHOCK_N60', 60, 0.05), ('SHOCK_N120', 120, 0.025),   # name, elements through the wall, first element (mm)
        ('SHOCK_N120_DT', 120, 0.025)]                         # time-step check: 10 x smaller time increments
NUM_CPUS = int(os.environ.get('SHOCK_CPUS', '1'))
ABQ = os.environ.get('ABQ_CMD', 'abaqus').strip().strip('"')
WORK_DIR = 'results_shock'


def log(msg):
    print(msg)
    with open('run_log.txt', 'a') as f:
        f.write(msg + '\n')


def radial_grid(n, first):
    """n elements from A_IN to B_OUT, geometric growth so that the first (inside) element is 'first' mm."""
    L = B_OUT - A_IN
    lo, hi = 1.0, 2.0
    for _ in range(200):                       # find growth ratio q: first * (q^n - 1)/(q - 1) = L
        q = 0.5 * (lo + hi)
        s = first * (q ** n - 1.0) / (q - 1.0)
        if s > L:
            hi = q
        else:
            lo = q
    r = [A_IN]
    for i in range(n):
        r.append(r[-1] + first * q ** i)
    r[-1] = B_OUT
    return r, q


def write_input(name, n, first):
    fine_dt = name.endswith('_DT')
    r, q = radial_grid(n, first)
    L = []
    A = L.append
    A('*HEADING')
    A('%s: thermal shock, pipe a %g b %g mm, %d elements through the wall (first %g mm, growth %.4f)' % (name, A_IN, B_OUT, n, first, q))
    A('*NODE')
    for i, ri in enumerate(r):
        A('%d, %.6f, 0.' % (i + 1, ri))
        A('%d, %.6f, %.6f' % (1001 + i, ri, H_STRIP))
    A('*ELEMENT, TYPE=CAX4T, ELSET=WALL')
    for i in range(n):
        A('%d, %d, %d, %d, %d' % (i + 1, i + 1, i + 2, 1002 + i, 1001 + i))
    A('*NSET, NSET=BOTTOM, GENERATE')
    A('1, %d, 1' % (n + 1))
    A('*NSET, NSET=TOP, GENERATE')
    A('1001, %d, 1' % (1001 + n))
    A('*NSET, NSET=INSIDE')
    A('1, 1001')
    A('*NSET, NSET=ALLN')
    A('BOTTOM, TOP')
    A('*SOLID SECTION, ELSET=WALL, MATERIAL=STEEL')
    A('*MATERIAL, NAME=STEEL')
    A('*ELASTIC')
    A('%g, %g' % (E_MOD, NU))
    A('*EXPANSION, ZERO=%g' % T0)
    A('%g' % ALPHA)
    A('*CONDUCTIVITY')
    A('%g' % K_COND)
    A('*DENSITY')
    A('%g' % RHO)
    A('*SPECIFIC HEAT')
    A('%g' % C_HEAT)
    # top edge stays plane: u_z(node) - u_z(master 1001) = 0
    for i in range(1, n + 1):
        A('*EQUATION')
        A('2')
        A('%d, 2, 1., 1001, 2, -1.' % (1001 + i))
    A('*BOUNDARY')
    A('BOTTOM, 2, 2')
    A('*INITIAL CONDITIONS, TYPE=TEMPERATURE')
    A('ALLN, %g' % T0)
    A('*AMPLITUDE, NAME=JUMP, DEFINITION=TABULAR')
    A('0., 1., %g, 1.' % (10 * T_END))
    A('*TIME POINTS, NAME=TP')
    L.extend([', '.join('%g' % t for t in OUT_TIMES[i:i + 8]) for i in range(0, len(OUT_TIMES), 8)])
    A('*STEP, NAME=SHOCK, INC=100000')
    A('*COUPLED TEMPERATURE-DISPLACEMENT, CREEP=NONE, DELTMX=%s' % ('5.' if fine_dt else '50.'))
    A('1e-4, %g, 1e-8, %s' % (T_END, '0.2' if fine_dt else '2.'))
    A('*BOUNDARY, AMPLITUDE=JUMP')
    A('INSIDE, 11, 11, %g' % TS)
    A('*OUTPUT, FIELD, TIME POINTS=TP')
    A('*NODE OUTPUT')
    A('NT, U')
    A('*ELEMENT OUTPUT, POSITION=NODES')
    A('S')
    A('*END STEP')
    with open(name + '.inp', 'w') as f:
        f.write('\n'.join(L) + '\n')
    return r


def run(name):
    if os.path.exists(name + '.sta') and 'COMPLETED SUCCESSFULLY' in open(name + '.sta').read().upper():
        return True, 0.0
    t0 = time.time()
    cmd = '"%s" job=%s cpus=%d interactive ask_delete=OFF' % (ABQ, name, NUM_CPUS) if ABQ != 'abaqus' \
        else 'abaqus job=%s cpus=%d interactive ask_delete=OFF' % (name, NUM_CPUS)
    subprocess.call(cmd, shell=True)
    ok = os.path.exists(name + '.sta') and 'COMPLETED SUCCESSFULLY' in open(name + '.sta').read().upper()
    return ok, time.time() - t0


def read_odb(name, r):
    """Temperature and averaged nodal stresses (radial, axial, hoop) on the bottom row of nodes at every output time."""
    from odbAccess import openOdb
    odb = openOdb(name + '.odb', readOnly=True)
    rows = []
    try:
        st = odb.steps['SHOCK']
        for kf in range(1, len(st.frames)):          # (Abaqus frame arrays do not take slices like frames[1:])
            fr = st.frames[kf]
            t = fr.frameValue
            temp = {}
            for v in fr.fieldOutputs['NT11'].values:
                temp[v.nodeLabel] = v.data
            acc = {}
            for v in fr.fieldOutputs['S'].values:          # element nodal values -> average at each node
                n = v.nodeLabel
                s = acc.setdefault(n, [0.0, 0.0, 0.0, 0])
                s[0] += v.data[0]                          # S11 radial
                s[1] += v.data[1]                          # S22 axial (z)
                s[2] += v.data[2]                          # S33 hoop
                s[3] += 1
            for i, ri in enumerate(r):
                n = i + 1
                if n not in acc:
                    continue
                s = acc[n]
                rows.append((t, ri, temp.get(n, float('nan')), s[0] / s[3], s[1] / s[3], s[2] / s[3]))
    finally:
        odb.close()
    return rows


def main():
    if not os.path.isdir(WORK_DIR):
        os.makedirs(WORK_DIR)
    os.chdir(WORK_DIR)
    lim = E_MOD * ALPHA * (T0 - TS) / (1.0 - NU)
    kappa = K_COND / (RHO * C_HEAT)
    log('Case 22 (S21) thermal shock: kappa = %.3f mm^2/s, wall time (b-a)^2/kappa = %.1f s, t->0 limit E alpha dT/(1-nu) = %.1f MPa'
        % (kappa, (B_OUT - A_IN) ** 2 / kappa, lim))
    for (name, n, first) in JOBS:
        r = write_input(name, n, first)
        ok, wall = run(name)
        if not ok:
            log('%s: job failed - see %s.dat / .msg / .sta' % (name, name))
            continue
        try:
            rows = read_odb(name, r)
        except Exception:
            import traceback
            log('%s: the run finished, but reading %s.odb failed:' % (name, name))
            log(traceback.format_exc())
            continue
        with open(name + '_fields.csv', 'w') as f:
            f.write('time_s,r_mm,T_C,S_radial_MPa,S_axial_MPa,S_hoop_MPa\n')
            for x in rows:
                f.write('%g,%.5f,%.4f,%.4f,%.4f,%.4f\n' % x)
        ins = [x for x in rows if abs(x[1] - A_IN) < 1e-6]
        log('%s: %d elements, %.0f s. Inside surface:' % (name, n, wall))
        for x in ins:
            log('    t %6.1f s: T %6.1f C, hoop %7.1f MPa, axial %7.1f MPa' % (x[0], x[2], x[5], x[4]))
    log('Done.')


if __name__ == '__main__':
    main()
