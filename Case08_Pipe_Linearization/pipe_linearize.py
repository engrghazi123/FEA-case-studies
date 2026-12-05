# -*- coding: utf-8 -*-
"""
Case 08 - Stress through the wall of a thick pipe under internal pressure: Abaqus against the Lame solution, and the
split of the stress into MEMBRANE + BENDING + PEAK parts ('stress linearization', as ASME VIII-2 Annex 5-A and
EN 13445-3 ask for design by analysis).

Exact answers (closed-end pipe, inner radius a, outer radius b, wall t = b - a, internal pressure p, K = p a^2/(b^2-a^2)):
    hoop    s_th(r) = K (1 + b^2/r^2)      radial  s_r(r) = K (1 - b^2/r^2)      axial  s_z = K
Linearization along the wall (x from the inside, 0..t):
    membrane  s_m = (1/t)   int s dx              bending (value at the inner surface)  s_b = (6/t^2) int s (t/2 - x) dx
Closed forms (derived for this case, also checked numerically):
    hoop membrane  = p a / t          (exactly the thin-wall formula, for ANY thickness: it is just equilibrium)
    hoop bending   = (6/t^2) K b^2 [ (a+b) t /(2ab) - ln(b/a) ]
    radial membrane = -p a /(a+b)     (Annex 5-A takes bending of the hoop and axial stresses only)
    peak (inner surface) = s_th(a) - (membrane + bending)

The script writes the Abaqus input files itself (no CAE), runs them, reads the stresses with the Abaqus result-file
library, linearizes them and writes results_pipe/pipe_results.csv, pipe_paths.csv, summary.txt, run_log.txt.
RUN: double-click run_pipe_linearize_laptop.bat (it calls: abaqus python pipe_linearize.py). Linear, small, fast.

MODEL: axisymmetric strip of the wall (CAX8 or CAX4), height h = t/2, 2 elements high.  Inner face: pressure p.
Bottom: axial movement fixed.  Top: axial tension K (the closed-end load), so the top stays flat as in the exact case.
UNITS: mm, N, MPa.
"""
from __future__ import print_function
import os, sys, math, time, subprocess

E, NU, P = 210000.0, 0.3, 100.0
A = 100.0                                    # inner radius (mm)
B_OVER_A = [1.2, 1.5, 2.0]
N_THROUGH = [1, 2, 4, 8, 16]                 # elements through the wall
ELEMENTS = ['CAX8', 'CAX4']
CPUS = int(os.environ.get('PIPE_CPUS', '1'))
ABQ = os.environ.get('ABQ_CMD', 'abaqus')
WORK = 'results_pipe'
LOGFILE = os.path.join(WORK, 'run_log.txt')


def log(msg):
    print(msg)
    sys.stdout.flush()
    with open(LOGFILE, 'a') as f:
        f.write(msg + '\n')


# ---------------- exact solution ----------------
def exact(a, b):
    t = b - a
    K = P * a * a / (b * b - a * a)
    hoop = lambda r: K * (1 + b * b / (r * r))
    rad = lambda r: K * (1 - b * b / (r * r))
    hm = P * a / t
    hb = 6.0 / t ** 2 * K * b * b * ((a + b) * t / (2 * a * b) - math.log(b / a))
    rm = -P * a / (a + b)
    return dict(K=K, hoop=hoop, rad=rad, hoop_m=hm, hoop_b=hb, rad_m=rm, ax=K,
                hoop_in=hoop(a), hoop_out=hoop(b), peak=hoop(a) - hm - hb)


def mises(s1, s2, s3):
    return math.sqrt(0.5 * ((s1 - s2) ** 2 + (s2 - s3) ** 2 + (s3 - s1) ** 2))


# ---------------- input file ----------------
def write_inp(job, a, b, ne, et):
    t = b - a
    h = t / 2.0
    nz = 2
    quad = et == 'CAX8'
    nr_n = 2 * ne + 1 if quad else ne + 1
    nz_n = 2 * nz + 1 if quad else nz + 1
    nid = lambda i, j: j * nr_n + i + 1
    used = set()
    els = []
    for j in range(nz):
        for i in range(ne):
            if quad:
                i0, j0 = 2 * i, 2 * j
                c = [nid(i0, j0), nid(i0 + 2, j0), nid(i0 + 2, j0 + 2), nid(i0, j0 + 2),
                     nid(i0 + 1, j0), nid(i0 + 2, j0 + 1), nid(i0 + 1, j0 + 2), nid(i0, j0 + 1)]
            else:
                c = [nid(i, j), nid(i + 1, j), nid(i + 1, j + 1), nid(i, j + 1)]
            els.append(c)
            used.update(c)
    out = ['*Heading', '%s  a = %g, b = %g, %d x %d %s' % (job, a, b, ne, nz, et),
           '*Preprint, echo=NO, model=NO, history=NO, contact=NO', '*Node']
    for j in range(nz_n):
        for i in range(nr_n):
            if nid(i, j) in used:
                out.append('%d, %.8f, %.8f' % (nid(i, j), a + t * i / (nr_n - 1), h * j / (nz_n - 1)))
    out.append('*Element, type=%s, elset=WALL' % et)
    for k, c in enumerate(els):
        out.append('%d, ' % (k + 1) + ', '.join(str(x) for x in c))
    inner = [k + 1 for k in range(len(els)) if k % ne == 0]
    top = [k + 1 for k in range(len(els)) if k // ne == nz - 1]
    out.append('*Elset, elset=INNER')                     # at most 16 items per data line (Abaqus rule)
    out += [', '.join(str(x) for x in inner[k:k + 8]) for k in range(0, len(inner), 8)]
    out.append('*Elset, elset=TOPE')
    out += [', '.join(str(x) for x in top[k:k + 8]) for k in range(0, len(top), 8)]
    out += ['*Nset, nset=BOTTOM, generate', '%d, %d, 1' % (nid(0, 0), nid(nr_n - 1, 0))]
    out += ['*Material, name=STEEL', '*Elastic', '%g, %g' % (E, NU)]
    out += ['*Solid Section, elset=WALL, material=STEEL']
    out += ['*Boundary', 'BOTTOM, 2, 2']
    out += ['*Step, name=PRESSURE', '*Static']
    K = P * a * a / (b * b - a * a)
    out += ['*Dload', 'INNER, P4, %.8f' % P, 'TOPE, P3, %.8f' % (-K)]    # face 4 = inner, face 3 = top
    out += ['*Output, field', '*Element Output, position=NODES', 'S', '*Node Output', 'U', '*End Step']
    with open(job + '.inp', 'w') as fh:
        fh.write('\n'.join(out) + '\n')
    return nr_n, nz_n, h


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
    subprocess.call('%s job=%s cpus=%d interactive ask_delete=OFF' % (ABQ, job, CPUS), shell=True)
    return finished(job), time.time() - t0


def path_stresses(job, a, b, h):
    """Averaged nodal stresses on the mid-height line z = h/2 (an element edge): list of (r, s_r, s_z, s_th)."""
    from odbAccess import openOdb
    odb = openOdb(job + '.odb', readOnly=True)
    try:
        inst = odb.rootAssembly.instances[list(odb.rootAssembly.instances.keys())[0]]
        xyz = dict((n.label, n.coordinates) for n in inst.nodes)
        fr = odb.steps['PRESSURE'].frames[-1]
        acc = {}
        from abaqusConstants import ELEMENT_NODAL
        for v in fr.fieldOutputs['S'].getSubset(position=ELEMENT_NODAL).values:
            x = xyz[v.nodeLabel]
            if abs(x[1] - h / 2.0) > 1e-6 * h:
                continue
            s = acc.setdefault(v.nodeLabel, [0.0, 0.0, 0.0, 0])
            s[0] += v.data[0]; s[1] += v.data[1]; s[2] += v.data[2]; s[3] += 1
        pts = sorted([(xyz[k][0], s[0] / s[3], s[1] / s[3], s[2] / s[3]) for k, s in acc.items()])
    finally:
        odb.close()
    return pts


def linearize(pts, quad, a, t):
    """Membrane and bending (at the inner surface) of each component along the path, integrating the FE
    interpolation exactly: quadratic per element for CAX8, linear for CAX4 (Simpson's rule is exact for both)."""
    step = 2 if quad else 1
    res = []
    for comp in (1, 2, 3):
        im = ib = 0.0
        for k in range(0, len(pts) - 1, step):
            r0, r2 = pts[k][0], pts[k + step][0]
            f0, f2 = pts[k][comp], pts[k + step][comp]
            if quad:
                r1, f1 = pts[k + 1][0], pts[k + 1][comp]
            else:
                r1, f1 = 0.5 * (r0 + r2), 0.5 * (f0 + f2)
            w = (r2 - r0) / 6.0
            g = lambda r, f: f * (t / 2.0 - (r - a))
            im += w * (f0 + 4 * f1 + f2)
            ib += w * (g(r0, f0) + 4 * g(r1, f1) + g(r2, f2))
        res.append((im / t, 6.0 * ib / t ** 2))
    return res      # [(m, b) for s_r, s_z, s_th]


def main():
    if not os.path.exists(WORK):
        os.makedirs(WORK)
    os.chdir(WORK)
    global LOGFILE
    LOGFILE = 'run_log.txt'
    log('=' * 100)
    log('Case 08 pipe stress linearization started %s   p = %g MPa, a = %g mm, E = %g, nu = %g'
        % (time.strftime('%Y-%m-%d %H:%M'), P, A, E, NU))
    res = 'pipe_results.csv'
    with open(res, 'w') as f:
        f.write('job,b_over_a,t_mm,element,n_through,hoop_in_FE,hoop_in_exact,hoop_in_err_pct,hoop_out_FE,hoop_out_exact,'
                'hoop_m_FE,hoop_m_exact,hoop_m_err_pct,hoop_b_FE,hoop_b_exact,hoop_b_err_pct,rad_m_FE,rad_m_exact,'
                'ax_m_FE,ax_exact,peak_FE,peak_exact,Pm_mises_FE,Pm_mises_exact,PmPb_mises_in_FE,PmPb_mises_in_exact,'
                'wall_s,status\n')
    pf = open('pipe_paths.csv', 'w')
    pf.write('job,r_mm,s_r_FE,s_z_FE,s_th_FE,s_r_exact,s_th_exact\n')
    for ba in B_OVER_A:
        a, b = A, A * ba
        t = b - a
        ex = exact(a, b)
        Pm_ex = mises(ex['rad_m'], ex['ax'], ex['hoop_m'])
        PmPb_ex = mises(ex['rad_m'], ex['ax'], ex['hoop_m'] + ex['hoop_b'])
        log('-- b/a = %.2f, t = %.1f mm: exact hoop inner %.2f, outer %.2f; membrane %.3f (= p a/t), bending %.3f, '
            'peak %.3f MPa' % (ba, t, ex['hoop_in'], ex['hoop_out'], ex['hoop_m'], ex['hoop_b'], ex['peak']))
        for et in ELEMENTS:
            for ne in N_THROUGH:
                job = 'PIPE_ba%03d_%s_n%02d' % (int(round(ba * 100)), et, ne)
                nr_n, nz_n, h = write_inp(job, a, b, ne, et)
                ok, wall = run(job)
                if not ok:
                    log('   %s FAILED' % job)
                    with open(res, 'a') as f:
                        f.write('%s,%.2f,%.2f,%s,%d' % (job, ba, t, et, ne) + ',' * 22 + '%.0f,FAILED\n' % wall)
                    continue
                pts = path_stresses(job, a, b, h)
                (rm, rb), (zm, zb), (hm, hb) = linearize(pts, et == 'CAX8', a, t)
                hin, hout = pts[0][3], pts[-1][3]
                peak = hin - hm - hb
                Pm = mises(rm, zm, hm)
                PmPb = mises(rm, zm, hm + hb)          # Annex 5-A: bending of hoop and axial only
                for (r, sr, sz, sth) in pts:
                    pf.write('%s,%.5f,%.4f,%.4f,%.4f,%.4f,%.4f\n' % (job, r, sr, sz, sth, ex['rad'](r), ex['hoop'](r)))
                e_ = lambda x, y: 100.0 * (x - y) / y
                log('   %-24s hoop inner %8.3f (%+.3f %%)  membrane %8.3f (%+.4f %%)  bending %7.3f (%+.3f %%)  '
                    'peak %6.3f (exact %.3f)' % (job, hin, e_(hin, ex['hoop_in']), hm, e_(hm, ex['hoop_m']), hb,
                                                 e_(hb, ex['hoop_b']), peak, ex['peak']))
                with open(res, 'a') as f:
                    f.write('%s,%.2f,%.2f,%s,%d,%.4f,%.4f,%.4f,%.4f,%.4f,%.4f,%.4f,%.5f,%.4f,%.4f,%.4f,%.4f,%.4f,'
                            '%.4f,%.4f,%.4f,%.4f,%.4f,%.4f,%.4f,%.4f,%.0f,OK\n'
                            % (job, ba, t, et, ne, hin, ex['hoop_in'], e_(hin, ex['hoop_in']), hout, ex['hoop_out'],
                               hm, ex['hoop_m'], e_(hm, ex['hoop_m']), hb, ex['hoop_b'], e_(hb, ex['hoop_b']),
                               rm, ex['rad_m'], zm, ex['ax'], peak, ex['peak'], Pm, Pm_ex, PmPb, PmPb_ex, wall))
    pf.close()
    log('Finished %s' % time.strftime('%Y-%m-%d %H:%M'))


main()
