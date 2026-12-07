# -*- coding: utf-8 -*-
"""
Case 10b (S11) - the Case 10 AXIAL tubes again, in LS-DYNA: a second-solver check of the Abaqus results.

Case 10 section 8 (Abaqus/Standard, Riks, S4R) pushed 15 tubes along their axis: D = 10 m, L = 2 D, D/t 80 / 120 / 160 /
200 / 240, perfect and with one ring-shaped weld depression (EN 1993-1-6 classes A and C) at mid-length. This script
writes the SAME 15 tubes for LS-DYNA (explicit, run slowly so that it behaves like a static test):
  - same geometry, same mesh rule (0.172 sqrt(R t) along, 0.344 sqrt(R t) around), same dent shape and depth
    (Rotter & Teng 1989 shape, scaled with the same straight-gauge rule; uses calibrate_dent.py from Case 10);
  - S355 elastic - perfectly plastic, f_y by plate thickness (EN 10025-2), no strain-rate effect;
  - shells: ELFORM 16 (fully integrated, as close as LS-DYNA gets to a static shell), 5 points through the thickness;
  - ends as in Abaqus (rigid end plates): bottom ring fully fixed; top ring: x, z and all rotations fixed, pushed down
    along the tube axis (y) with a prescribed movement: smooth start over 0.1 s, then constant speed, 70 mm in 0.6 s
    (the peak in Abaqus is at about 25-35 mm of shortening);
  - result: force at the bottom ring (spcforc) / squash load N_pl = 2 pi R t f_y, against the shortening of the tube.
    A static check: kinetic energy must stay small compared with internal energy (glstat).
Units: tonne, mm, s, N, MPa.   Usage: python tube_axial_k.py  -> runs/<job>/<job>.k
Note: every number on a keyword card is kept to at most 10 characters (LS-DYNA limit), see fmt().
"""
from __future__ import print_function
import os, sys, math

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import calibrate_dent as cal

E, NU, RHO = 210000.0, 0.3, 7.85e-9
R = 5000.0
L = 20000.0
C_MERID, C_CIRC = 0.172, 0.344
U0 = {'A': 0.006, 'C': 0.016}
DT_LIST = [80, 120, 160, 200, 240]
KINDS = ['GMNA', 'A', 'C']
END, T_RAMP, U_END = 0.6, 0.1, 70.0          # s, s, mm


def fmt(*v):
    """Comma-separated card; every number at most 10 characters (LS-DYNA limit for one item)."""
    out = []
    for x in v:
        if isinstance(x, float):
            s = '%.6g' % x
            p = 5
            while len(s) > 10 and p > 0:
                s = ('%.*e' % (p, x)).replace('e-0', 'e-').replace('e+0', 'e+')
                p -= 1
            out.append(s)
        else:
            out.append(str(x))
    return ', '.join(out)


def fy_of(t):
    for tmax, f in ((16, 355.0), (40, 345.0), (63, 335.0), (80, 325.0), (100, 315.0), (150, 295.0)):
        if t <= tmax + 1e-9:
            return f
    raise ValueError('t > 150 mm')


def rt_unit(x, lam):
    a = math.pi * abs(x) / lam
    return math.exp(-a) * (math.cos(a) + math.sin(a))


def weld_depth(t, q):
    """Same as dt_cylinder.py (Case 10): dent depth d0 so that a straight gauge 4 sqrt(R t) long reads U0 * l_gx."""
    lam = math.pi * math.sqrt(R * t) / (3.0 * (1.0 - NU ** 2)) ** 0.25
    lg = 4.0 * math.sqrt(R * t)
    n = 2400
    prof = [(-3.0 * lg + 6.0 * lg * i / float(n), 0.0) for i in range(n + 1)]
    prof = [(x, -rt_unit(x, lam)) for x, _ in prof]
    gd, _ = cal.gauge_depth(prof, lg, step=6.0 * lg / n)
    return U0[q] * lg / gd, lam


def job_name(dt, kind):
    return 'DT%03d_%s_AX' % (dt, kind)


def write_job(dt, kind, root):
    job = job_name(dt, kind)
    t = 2.0 * R / dt
    fy = fy_of(t)
    srt = math.sqrt(R * t)
    nc = int(math.ceil(2.0 * math.pi * R / (C_CIRC * srt) / 4.0) * 4)
    nm = int(math.ceil(L / (C_MERID * srt) / 2.0) * 2)
    d0, lam = (0.0, 1.0) if kind == 'GMNA' else weld_depth(t, kind)
    npl = 2.0 * math.pi * R * t * fy
    nid = lambda i, j: j * nc + (i % nc) + 1
    L_ = []
    A = L_.append
    A('*KEYWORD')
    A('*TITLE')
    A('%s  tube R %.0f, t %.3f (D/t %d), L %.0f, fy %.0f, %s' % (job, R, t, dt, L, fy,
      'perfect' if kind == 'GMNA' else 'weld depression class %s, d0 %.3f mm' % (kind, d0)))
    A('$ %d around x %d along = %d shells; squash load N_pl = %.6e N; top pushed %g mm in %g s' % (nc, nm, nc * nm, npl, U_END, END))
    A('*CONTROL_TERMINATION')
    A(fmt(END))
    A('*CONTROL_TIMESTEP')
    A(fmt(0.0, 0.9))
    A('*CONTROL_ENERGY')
    A(fmt(2, 2, 2, 2))
    hdt = END / 600.0
    for kw in ('GLSTAT', 'MATSUM', 'SPCFORC', 'NODOUT'):
        A('*DATABASE_' + kw)
        A(fmt(hdt, 3))
    A('*DATABASE_HISTORY_NODE')
    jm = nm // 2
    A(fmt(nid(0, nm), nid(0, jm), nid(nc // 2, jm), nid(nc // 4, jm)))
    A('*DATABASE_BINARY_D3PLOT')
    A(fmt(END / 30.0))
    A('*PART')
    A('tube')
    A(fmt(1, 1, 1))
    A('*SECTION_SHELL')
    A(fmt(1, 16, 0.833333, 5))
    A(fmt(t, t, t, t))
    A('*MAT_PIECEWISE_LINEAR_PLASTICITY')
    A(fmt(1, RHO, E, NU, fy, 0.0))
    A(fmt(0.0, 0.0, 0, 0, 0.0))
    A('$ cards 3 and 4 (EPS, ES) empty: perfectly plastic with SIGY, ETAN = 0')
    A(fmt(0.0))
    A(fmt(0.0))
    bot = [nid(i, 0) for i in range(nc)]
    top = [nid(i, nm) for i in range(nc)]
    for sid, lst in ((1, bot), (2, top)):
        A('*SET_NODE_LIST')
        A(fmt(sid))
        for a in range(0, len(lst), 8):
            A(fmt(*lst[a:a + 8]))
    A('$ bottom end (rigid plate in Abaqus): fully fixed; its reaction force is the tube force')
    A('*BOUNDARY_SPC_SET')
    A(fmt(1, 0, 1, 1, 1, 1, 1, 1))
    A('$ top end (rigid plate in Abaqus): x, z and all rotations fixed; pushed in -y')
    A('*BOUNDARY_SPC_SET')
    A(fmt(2, 0, 1, 0, 1, 1, 1, 1))
    A('*BOUNDARY_PRESCRIBED_MOTION_SET')
    A('$ NSID, DOF 2 (y), VAD 0 (velocity), LCID 1, SF -1 (downwards)')
    A(fmt(2, 2, 0, 1, -1.0))
    A('*DEFINE_CURVE')
    A('$ velocity: smooth (half-cosine) start over T_RAMP, then constant; total movement U_END at END')
    A(fmt(1))
    v = U_END / (END - 0.5 * T_RAMP)
    for k in range(11):
        tt = T_RAMP * k / 10.0
        A(fmt(tt, v * 0.5 * (1.0 - math.cos(math.pi * k / 10.0))))
    A(fmt(END * 2.0, v))
    A('*NODE')
    for j in range(nm + 1):
        y = L * j / nm
        w = -d0 * rt_unit(y - L / 2.0, lam) if d0 > 0.0 and abs(y - L / 2.0) < 8.0 * lam else 0.0
        rr = R + w
        for i in range(nc):
            th = 2.0 * math.pi * i / nc
            A('%8d%16.6f%16.6f%16.6f' % (nid(i, j), rr * math.cos(th), y, rr * math.sin(th)))
    A('*ELEMENT_SHELL')
    k = 0
    for j in range(nm):
        for i in range(nc):
            k += 1
            A('%8d%8d%8d%8d%8d%8d' % (k, 1, nid(i, j), nid(i, j + 1), nid(i + 1, j + 1), nid(i + 1, j)))
    A('*END')
    d = os.path.join(root, job)
    if not os.path.isdir(d):
        os.makedirs(d)
    with open(os.path.join(d, job + '.k'), 'w') as f:
        f.write('\n'.join(L_) + '\n')
    return dict(job=job, t=t, fy=fy, nc=nc, nm=nm, n_el=k, d0=d0, npl=npl, v=v)


def check_cards(path):
    """Every item on a keyword card at most 10 characters (data blocks with fixed columns excluded)."""
    bad, sec = 0, None
    for line in open(path):
        line = line.rstrip('\n')
        if line.startswith('*'):
            sec = line
            continue
        if line.startswith('$') or sec in ('*NODE', '*ELEMENT_SHELL', '*TITLE', '*PART'):
            continue
        bad += sum(1 for it in line.split(',') if len(it.strip()) > 10)
    return bad


if __name__ == '__main__':
    root = os.path.join(HERE, 'runs')
    with open(os.path.join(HERE, 'S11_jobs.csv'), 'w') as f:
        f.write('job,D_over_t,kind,t_mm,fy_MPa,d0_mm,elements,N_pl_N,speed_mm_s\n')
        for dt in DT_LIST:
            for kind in KINDS:
                r = write_job(dt, kind, root)
                bad = check_cards(os.path.join(root, r['job'], r['job'] + '.k'))
                assert bad == 0, '%s: %d items longer than 10 characters' % (r['job'], bad)
                f.write('%s,%d,%s,%.3f,%.0f,%.3f,%d,%.6e,%.2f\n' % (r['job'], dt, kind, r['t'], r['fy'], r['d0'], r['n_el'],
                                                                   r['npl'], r['v']))
                print('%-14s t %7.3f fy %.0f d0 %6.2f mm  %6d shells (%d x %d)  N_pl %.4e N' % (
                    r['job'], r['t'], r['fy'], r['d0'], r['n_el'], r['nc'], r['nm'], r['npl']))
