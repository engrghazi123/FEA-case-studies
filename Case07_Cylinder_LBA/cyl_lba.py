# -*- coding: utf-8 -*-
"""
Case 07 - Linear buckling (LBA) of a cylinder under uniform axial compression, checked against the classical value
    sigma_cl = E t / ( r sqrt(3(1 - nu^2)) )  = 0.605 E t / r   (nu = 0.3)
EN 1993-1-6 uses this value directly (C_x = 1) for 'medium' cylinders, 1.7 < omega <= 0.5 r/t, omega = L / sqrt(r t).

The script writes the Abaqus input files itself (no CAE), runs them, reads the results and writes
    results_cyl/cyl_results.csv   (one line per run)
    results_cyl/cyl_modes.csv     (the first 20 eigenvalues of every run, with the wave pattern of each mode)
    results_cyl/summary.txt
RUN: double-click run_cyl_lba_laptop.bat  (it calls:  abaqus python cyl_lba.py).  Linear analysis only.

MODEL
  - mid-surface radius r = 1000 mm, thickness t from r/t, length L = OMEGA * sqrt(r t)
  - regular mesh of S4 shells (full integration: no hourglass modes in an eigenvalue analysis);
    element size about sqrt(r t) / N  (N = elements per sqrt(r t); the classical axisymmetric half-wave is 1.728 sqrt(r t))
  - both ends: radial and circumferential movement fixed (cylindrical system, *TRANSFORM);
    bottom end also fixed axially; top end free axially and loaded.
    CLAMPED: rotations also fixed at both ends.  SIMPLE: rotations free.
  - load: 1 MPa uniform axial compression on the top edge (node forces sigma * t * arc length),
    so each eigenvalue IS the critical stress in MPa.
  - *BUCKLE (Lanczos), 20 eigenvalues.
UNITS: mm, N, MPa.
"""
from __future__ import print_function
import os, sys, math, re, time, subprocess

# ---------------- settings ----------------
E, NU = 210000.0, 0.3
R = 1000.0                      # mid-surface radius (mm)
OMEGA = 10.0                    # L / sqrt(r t)  -> 'medium' for r/t >= 20
N_EIG = 20
CPUS = int(os.environ.get('CYL_CPUS', '4'))
ABQ = os.environ.get('ABQ_CMD', 'abaqus')
WORK = 'results_cyl'
# (job, r/t, N elements per sqrt(rt), supports, element type)
RUNS = [
    ('CYL_rt100_N04_CL', 100, 4, 'CLAMPED', 'S4'),
    ('CYL_rt100_N06_CL', 100, 6, 'CLAMPED', 'S4'),
    ('CYL_rt100_N08_CL', 100, 8, 'CLAMPED', 'S4'),
    ('CYL_rt100_N12_CL', 100, 12, 'CLAMPED', 'S4'),
    ('CYL_rt100_N08_CL_S4R', 100, 8, 'CLAMPED', 'S4R'),
    ('CYL_rt100_N08_SS', 100, 8, 'SIMPLE', 'S4'),
    ('CYL_rt050_N08_CL', 50, 8, 'CLAMPED', 'S4'),
    ('CYL_rt050_N08_SS', 50, 8, 'SIMPLE', 'S4'),
    ('CYL_rt200_N08_CL', 200, 8, 'CLAMPED', 'S4'),
    ('CYL_rt200_N08_SS', 200, 8, 'SIMPLE', 'S4'),
    ('CYL_rt400_N08_CL', 400, 8, 'CLAMPED', 'S4'),
    ('CYL_rt400_N08_SS', 400, 8, 'SIMPLE', 'S4'),
]
_sel = [x.strip() for x in os.environ.get('CYL_RUNS', '').split(',') if x.strip()]
if _sel:
    RUNS = [r for r in RUNS if r[0] in _sel]


LOGFILE = os.path.join(WORK, 'run_log.txt')


def log(msg):
    print(msg)
    sys.stdout.flush()
    with open(LOGFILE, 'a') as f:
        f.write(msg + '\n')


def geometry(rt, n_per):
    t = R / rt
    s = math.sqrt(R * t)
    L = OMEGA * s
    h = s / n_per
    n_th = int(round(2 * math.pi * R / h / 4.0)) * 4          # multiple of 4
    n_z = max(4, int(round(L / h)))
    return t, s, L, n_th, n_z


def sigma_cl(t):
    return E * t / (R * math.sqrt(3.0 * (1.0 - NU ** 2)))


def write_inp(job, rt, n_per, bc, etype):
    t, s, L, n_th, n_z = geometry(rt, n_per)
    nid = lambda i, j: j * n_th + (i % n_th) + 1
    out = ['*Heading', '%s  r = %g, t = %g, L = %g mm, n_theta = %d, n_z = %d, %s, %s' % (job, R, t, L, n_th, n_z, bc, etype),
           '*Preprint, echo=NO, model=NO, history=NO, contact=NO', '*Node']
    for j in range(n_z + 1):
        z = L * j / n_z
        for i in range(n_th):
            a = 2 * math.pi * i / n_th
            out.append('%d, %.6f, %.6f, %.6f' % (nid(i, j), R * math.cos(a), R * math.sin(a), z))
    out.append('*Element, type=%s, elset=SHELL' % etype)
    e = 0
    for j in range(n_z):
        for i in range(n_th):
            e += 1     # n1 -> n2 along +theta, n4 along +z: outward normal
            out.append('%d, %d, %d, %d, %d' % (e, nid(i, j), nid(i + 1, j), nid(i + 1, j + 1), nid(i, j + 1)))
    out.append('*Nset, nset=BOT, generate')
    out.append('%d, %d, 1' % (nid(0, 0), nid(n_th - 1, 0)))
    out.append('*Nset, nset=TOP, generate')
    out.append('%d, %d, 1' % (nid(0, n_z), nid(n_th - 1, n_z)))
    out.append('*Nset, nset=ENDS')
    out.append('BOT, TOP')
    out += ['*Transform, nset=ENDS, type=C', '0., 0., 0., 0., 0., 1.']   # local 1 = radial, 2 = circumferential, 3 = axial
    out += ['*Material, name=STEEL', '*Elastic', '%g, %g' % (E, NU)]
    out += ['*Shell Section, elset=SHELL, material=STEEL', '%g, 5' % t]
    out += ['*Boundary', 'BOT, 1, 3', 'TOP, 1, 2']
    if bc == 'CLAMPED':
        out += ['BOT, 4, 6', 'TOP, 4, 6']
    out += ['*Step, name=BUCKLE, perturbation', '*Buckle, eigensolver=lanczos', '%d, , , ,' % N_EIG]
    f = 1.0 * t * 2 * math.pi * R / n_th          # 1 MPa x t x arc length per node (equal spacing)
    out += ['*Cload', 'TOP, 3, %.8f' % (-f)]     # local 3 = +z, so minus = compression
    out += ['*Output, field', '*Node Output', 'U', '*End Step']
    with open(job + '.inp', 'w') as fh:
        fh.write('\n'.join(out) + '\n')
    return t, s, L, n_th, n_z, n_th * n_z


def finished(job):
    if not os.path.exists(job + '.odb') or os.path.exists(job + '.lck'):
        return False
    for ext in ('.sta', '.msg'):
        if os.path.exists(job + ext):
            txt = open(job + ext).read().upper()
            if 'COMPLETED' in txt and 'NOT BEEN COMPLETED' not in txt and 'NOT COMPLETED' not in txt:
                return True
    return False


def run(job):
    if finished(job):
        log('   (%s already finished - results reused)' % job)
        return True, 0.0
    t0 = time.time()
    cmd = '%s job=%s cpus=%d interactive ask_delete=OFF' % (ABQ, job, CPUS)
    subprocess.call(cmd, shell=True)
    return finished(job), time.time() - t0


def analyse(job, n_th, n_z, L):
    from odbAccess import openOdb
    odb = openOdb(job + '.odb', readOnly=True)
    modes = []
    try:
        step = odb.steps['BUCKLE']
        frames = step.frames
        for kf in range(1, len(frames)):
            fr = frames[kf]
            m = re.search(r'EigenValue\s*=\s*([-+0-9.Ee]+)', fr.description)
            if not m:
                continue
            lam = float(m.group(1))
            ur = [[0.0] * n_th for _ in range(n_z + 1)]
            for v in fr.fieldOutputs['U'].values:
                k = v.nodeLabel - 1
                j, i = k // n_th, k % n_th
                a = 2 * math.pi * i / n_th
                ur[j][i] = v.data[0] * math.cos(a) + v.data[1] * math.sin(a)   # end nodes: local = global here
            jm, im, big = 0, 0, 0.0
            for j in range(n_z + 1):
                for i in range(n_th):
                    if abs(ur[j][i]) > big:
                        big, jm, im = abs(ur[j][i]), j, i
            ring = ur[jm]
            mx, mn = max(ring), min(ring)
            if mx * mn >= 0 and min(abs(mx), abs(mn)) > 0.5 * max(abs(mx), abs(mn)):
                n_circ = 0                                              # same sign all round: axisymmetric
            else:
                ch = sum(1 for i in range(n_th) if ring[i] * ring[(i + 1) % n_th] < 0)
                n_circ = ch // 2
            gen = [ur[j][im] for j in range(n_z + 1)]
            zc = []
            for j in range(n_z):
                if gen[j] * gen[j + 1] < 0:
                    zc.append(L * (j + gen[j] / (gen[j] - gen[j + 1])) / n_z)
            sp = sorted([zc[k + 1] - zc[k] for k in range(len(zc) - 1)])
            half = sp[len(sp) // 2] if sp else float('nan')
            modes.append((lam, n_circ, len(zc) + 1, half, L * jm / n_z))
    finally:
        odb.close()
    return modes


def main():
    if not os.path.exists(WORK):
        os.makedirs(WORK)
    os.chdir(WORK)
    global LOGFILE
    LOGFILE = 'run_log.txt'
    log('=' * 100)
    log('Case 07 cylinder LBA  started %s   E = %g, nu = %g, r = %g mm, omega = %g, %d cores'
        % (time.strftime('%Y-%m-%d %H:%M'), E, NU, R, OMEGA, CPUS))
    log('classical:  sigma_cl = E t / (r sqrt(3(1-nu^2))) = %.5f E t / r ;  axisymmetric half-wave = %.4f sqrt(rt)'
        % (1 / math.sqrt(3 * (1 - NU ** 2)), math.pi / (12 * (1 - NU ** 2)) ** 0.25))
    res = 'cyl_results.csv'
    if not os.path.exists(res):
        with open(res, 'w') as f:
            f.write('job,r_over_t,t_mm,L_mm,omega,N_per_sqrt_rt,supports,element,n_theta,n_z,elements,sigma_cl_MPa,'
                    'sigma_cr_FE_MPa,ratio_FE_cl,mode1_n_circ,mode1_axial_halfwaves,mode1_halfwave_mm,'
                    'halfwave_axisym_theory_mm,mode1_z_of_max_mm,eig20_MPa,spread_1_to_20_pct,wall_s,status\n')
    if not os.path.exists('cyl_modes.csv'):
        with open('cyl_modes.csv', 'w') as f:
            f.write('job,mode,sigma_cr_MPa,ratio_to_cl,n_circ,axial_halfwaves,halfwave_mm,z_of_max_mm\n')
    for job, rt, n_per, bc, et in RUNS:
        t, s, L, n_th, n_z, nel = write_inp(job, rt, n_per, bc, et)
        scl = sigma_cl(t)
        log('-- %s: r/t %g, t %.3f, L %.1f, %d x %d = %d elements, %s, %s, sigma_cl = %.2f MPa'
            % (job, rt, t, L, n_th, n_z, nel, bc, et, scl))
        ok, wall = run(job)
        if not ok:
            log('   FAILED (see %s.dat / %s.msg)' % (job, job))
            with open(res, 'a') as f:
                f.write('%s,%g,%.4f,%.2f,%g,%d,%s,%s,%d,%d,%d,%.3f,,,,,,,,,,%.0f,FAILED\n'
                        % (job, rt, t, L, OMEGA, n_per, bc, et, n_th, n_z, nel, scl, wall))
            continue
        modes = analyse(job, n_th, n_z, L)
        lam1, n1, m1, hw1, zm1 = modes[0]
        hw_th = math.pi * s / (12 * (1 - NU ** 2)) ** 0.25      # classical axisymmetric half-wave, 1.728 sqrt(rt)
        spread = 100 * (modes[-1][0] - lam1) / lam1
        log('   sigma_cr = %.2f MPa = %.4f x classical; mode 1: n = %d circumferential waves, %d axial half-waves '
            '(median %.1f mm; axisymmetric theory %.1f mm); 20 modes within %.2f %%; %.0f s'
            % (lam1, lam1 / scl, n1, m1, hw1, hw_th, spread, wall))
        with open(res, 'a') as f:
            f.write('%s,%g,%.4f,%.2f,%g,%d,%s,%s,%d,%d,%d,%.3f,%.3f,%.5f,%d,%d,%.2f,%.2f,%.1f,%.3f,%.3f,%.0f,OK\n'
                    % (job, rt, t, L, OMEGA, n_per, bc, et, n_th, n_z, nel, scl, lam1, lam1 / scl, n1, m1, hw1,
                       hw_th, zm1, modes[-1][0], spread, wall))
        with open('cyl_modes.csv', 'a') as f:
            for k, (lam, nc, mh, hw, zm) in enumerate(modes):
                f.write('%s,%d,%.3f,%.5f,%d,%d,%.2f,%.1f\n' % (job, k + 1, lam, lam / scl, nc, mh, hw, zm))
    # summary
    lines = ['Case 07 cylinder LBA - FE critical stress vs classical (sigma_cl = 0.605 E t / r)', '']
    for line in open(res).read().splitlines()[1:]:
        p = line.split(',')
        if p[-1] == 'OK':
            lines.append('%-22s r/t %4s  N %2s  %-7s %-3s  sigma_cr %9s MPa  = %s x classical   mode 1: n = %s, '
                         'axial half-waves %s   20 modes within %s %%'
                         % (p[0], p[1], p[5], p[6], p[7], p[12], p[13], p[14], p[15], p[20]))
        else:
            lines.append('%-22s %s' % (p[0], p[-1]))
    with open('summary.txt', 'w') as f:
        f.write('\n'.join(lines) + '\n')
    log('\n'.join(lines))
    log('Finished %s' % time.strftime('%Y-%m-%d %H:%M'))


main()
