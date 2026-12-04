# -*- coding: utf-8 -*-
"""
Case 13 (S10, step 1) - LOCAL DENTING of a monopile-size steel tube by a rigid flat indenter (ship side), LS-DYNA explicit.
Why: before the full boat impact (S10 step 2), check the denting resistance of the tube against the design curve for
local denting of tubes, DNV-RP-C204 (October 2010 edition) Sec. 3.6, Eq. (3.6) / Fig. 3-8:
    R / R_c = k c1 (w_d / D)^c2,  R_c = f_y t^2/4 sqrt(D/t),  c1 = 22 + 1.2 B/D,  c2 = 1.925 / (3.5 + B/D),  k = 1 here
    (not to be used for dents below w_d / D = 0.05).
The tubes are the Case 10 tubes: R = 5000 mm (D = 10 m), D/t = 80, 160, 240, S355 with f_y for the plate thickness.

MODEL (version 2, 2 Dec 2026: quarter model + faster shells, because version 1 - full tube, ELFORM 16 - was far too slow):
  - tube mid-surface radius R = 5000 mm, length L = 4 D = 40 m, both ends fully fixed (local denting study);
  - QUARTER MODEL: two symmetry planes, y = 0 (the plane of the push) and z = L/2 (mid-length).
    Modelled: y >= 0 and 0 <= z <= L/2. Forces from the model x 4 = forces on the whole tube;
  - shells ELFORM = 2 (Belytschko-Tsay), 5 points through the thickness, hourglass type 4 (QM = 0.05); one check run
    with ELFORM = 16 (fully integrated, hourglass type 8) for D/t 160, B/D 0.5;
    square elements h = 0.172 sqrt(R t): 136 / 96 / 78 mm for D/t 80 / 160 / 240;
  - perfectly plastic steel (MAT_024, f_y as in Case 10), no strain-rate effect (quasi-static);
  - indenter: rigid flat plate (MAT_020) in a y-z plane, width B along the tube (B/D = 0.25, 0.5, 1.0; half of it in the
    model), 1.2 D across (half in the model), at mid-length, pushed in -x with a velocity ramped to 2500 mm/s in 0.1 s,
    up to a dent of about 0.25 D = 2.5 m. Check after the run: kinetic energy small compared with internal energy;
  - contact plate - tube: automatic surface to surface, only with the front part of the tube near the plate
    (part 1), friction 0.1 (my pick);
  - DENT DEPTH = plate movement - movement of the back of the tube (node at x = -R, z = L/2); read in post.
  - units: tonne, mm, s, N, MPa.
OUTPUT: glstat, matsum, rcforc (contact force, x 4 for the whole tube), nodout (plate node, back node, front node);
  d3plot 25 frames.
Usage: python monopile_dent_k.py  -> runs/<job>/<job>.k for the jobs in jobs() (now: follow-up S10c, length study;
  S10b: jobs_v3(); step-1 runs: jobs_v2(), L = 4 D)
"""
from __future__ import print_function
import os, math

E, NU, RHO = 210000.0, 0.3, 7.85e-9
R = 5000.0
D = 2.0 * R
L = 4.0 * D
H_RULE = 0.172
FRIC = 0.1
V = 2500.0                # mm/s
T_RAMP = 0.1              # s
W_MAX = 0.25 * D          # mm
GAP = 10.0                # mm, start gap between the plate surface and the tube surface
TP = 20.0                 # rigid plate thickness (for contact only), mm
END = T_RAMP / 2.0 + (W_MAX + GAP - V * T_RAMP / 2.0) / V


def fy_of(t):
    for tmax, f in ((16, 355.0), (40, 345.0), (63, 335.0), (80, 325.0), (100, 315.0), (150, 295.0)):
        if t <= tmax + 1e-9:
            return f
    raise ValueError('t > 150 mm')


def jobs():
    """Follow-up S10c (3 Dec 2026): S10b showed that the dent force keeps falling as the tube gets longer (4 D -> 8 D -> 12 D).
    How long must the tube be before the answer stops changing? Same model, B/D = 0.5, longer tubes:
    D/t 160: 16 D and 24 D;  D/t 80 and 240: 12 D and 16 D. Tuple: job, D/t, B/D, ELFORM, end time, L / D."""
    out = [('DT160_B0p5_L16', 160, 0.5, 2, END, 16.0), ('DT160_B0p5_L24', 160, 0.5, 2, END, 24.0)]
    for dt in (80, 240):
        for ld in (12, 16):
            out.append(('DT%03d_B0p5_L%d' % (dt, ld), dt, 0.5, 2, END, float(ld)))
    return out


def jobs_v3():
    """Follow-up S10b (3 Dec 2026): is the high force at deep dents caused by the short, fully fixed tube?
    Same models as step 1, B/D = 0.5, but the tube is 8 D long (and 12 D for D/t 160). Tuple: job, D/t, B/D, ELFORM,
    end time, L / D."""
    out = []
    for dt in (80, 160, 240):
        out.append(('DT%03d_B0p5_L8' % dt, dt, 0.5, 2, END, 8.0))
    out.append(('DT160_B0p5_L12', 160, 0.5, 2, END, 12.0))
    return out


def jobs_v2():
    out = []
    for dt in (80, 160, 240):
        for bd in (0.25, 0.5, 1.0):
            out.append(('DT%03d_B%s' % (dt, ('%g' % bd).replace('.', 'p')), dt, bd, 2, END, 4.0))
    out.append(('DT160_B0p5_EF16', 160, 0.5, 16, END, 4.0))
    out.append(('DT160_B0p5_TEST', 160, 0.5, 2, 0.15, 4.0))
    return out


def fmt(*v):
    return ', '.join(('%.6g' % x) if isinstance(x, float) else str(x) for x in v)


def write_job(job, dt, bd, elform, endtim, root, l_over_d=4.0):
    L = l_over_d * D
    t = D / dt
    fy = fy_of(t)
    h = H_RULE * math.sqrt(R * t)
    B = bd * D
    nc = int(round(math.pi * R / h))               # elements around the HALF circumference (angle 0 .. pi)
    nz = int(round(0.5 * L / h))                   # elements along the HALF length (z = 0 .. L/2)
    ncn = nc + 1
    nodes = []
    for j in range(nz + 1):
        z = 0.5 * L * j / nz
        for k in range(ncn):
            a = math.pi * k / nc
            y = R * math.sin(a)
            if k == 0 or k == nc:
                y = 0.0
            nodes.append((j * ncn + k + 1, R * math.cos(a), y, z))
    zc = 0.5 * L - (0.5 * B + 0.5 * D)             # contact part: z above zc and the front half (x >= 0)
    elems = []
    for j in range(nz):
        for k in range(nc):
            n1 = j * ncn + k + 1
            n2 = n1 + 1
            zm = 0.5 * L * (j + 0.5) / nz
            am = math.pi * (k + 0.5) / nc
            pid = 1 if (zm >= zc and am <= 0.5 * math.pi + 0.2) else 3
            elems.append((j * nc + k + 1, pid, n1, n2, n2 + ncn, n1 + ncn))
    ntube = len(nodes)
    etube = len(elems)
    back = nz * ncn + nc + 1                       # x = -R, z = L/2
    front = nz * ncn + 1                           # x = +R, z = L/2
    bottom = list(range(1, ncn + 1))
    top = list(range(nz * ncn + 1, (nz + 1) * ncn + 1))
    sym_y = [j * ncn + 1 for j in range(nz + 1)] + [j * ncn + ncn for j in range(nz + 1)]
    # rigid plate: x = xp, y in [0, 0.6 D], z in [L/2 - B/2, L/2]
    xp = R + t / 2.0 + GAP + TP / 2.0
    py = int(round(0.6 * D / 200.0))
    pz = max(2, int(round(0.5 * B / 100.0)))
    for j in range(pz + 1):
        z = 0.5 * L - 0.5 * B + 0.5 * B * j / pz
        for k in range(py + 1):
            y = 0.6 * D * k / py
            nodes.append((ntube + j * (py + 1) + k + 1, xp, y, z))
    for j in range(pz):
        for k in range(py):
            n1 = ntube + j * (py + 1) + k + 1
            elems.append((etube + j * py + k + 1, 2, n1 + (py + 1), n1 + (py + 1) + 1, n1 + 1, n1))
    pnode = ntube + pz * (py + 1) + 1              # plate node at y = 0, z = L/2
    hdt = endtim / 1000.0
    L_ = []
    A = L_.append
    A('*KEYWORD')
    A('*TITLE')
    A('%s  QUARTER model, tube D %g mm, D/t %d (t %.2f mm, fy %g MPa), rigid plate B/D %g, L %g mm, h %.1f mm, ELFORM %d'
      % (job, D, dt, t, fy, bd, L, h, elform))
    A('$ plate node %d, back node %d, front node %d. Whole-tube force = 4 x contact force (rcforc).' % (pnode, back, front))
    A('$ dent depth = |u_x plate| - |u_x back| (both move in -x)')
    A('*CONTROL_TERMINATION')
    A(fmt(endtim))
    A('*CONTROL_TIMESTEP')
    A(fmt(0.0, 0.9))
    A('*CONTROL_ENERGY')
    A(fmt(2, 2, 2, 2))
    for kw in ('GLSTAT', 'MATSUM', 'RCFORC', 'NODOUT'):
        A('*DATABASE_' + kw)
        A(fmt(hdt, 3))
    A('*DATABASE_HISTORY_NODE')
    A(fmt(pnode, back, front))
    A('*DATABASE_BINARY_D3PLOT')
    A(fmt(endtim / 25.0))
    for pid, title in ((1, 'tube near the plate (contact part)'), (3, 'tube, rest')):
        A('*PART')
        A(title)
        A(fmt(pid, 1, 1, 0, 1))
    A('*SECTION_SHELL')
    A(fmt(1, elform, 0.833333, 5))
    A(fmt(t, t, t, t))
    A('*HOURGLASS')
    if elform == 16:
        A(fmt(1, 8, 0.1))
    else:
        A(fmt(1, 4, 0.05))
    A('*MAT_PIECEWISE_LINEAR_PLASTICITY')
    A(fmt(1, RHO, E, NU, fy, 0.0))
    A(fmt(0.0, 0.0, 0, 0, 0.0))
    A('$ cards 3 and 4 (EPS, ES) empty: perfectly plastic with SIGY, ETAN = 0')
    A(fmt(0.0))
    A(fmt(0.0))
    A('*PART')
    A('rigid plate (ship side)')
    A(fmt(2, 2, 2, 0, 0))
    A('*SECTION_SHELL')
    A(fmt(2, 2, 0.833333, 2))
    A(fmt(TP, TP, TP, TP))
    A('*MAT_RIGID')
    A(fmt(2, RHO, E, NU))
    A('$ CMO = 1: constraints in global axes; CON1 = 5: y and z fixed (x free); CON2 = 7: all rotations fixed')
    A(fmt(1.0, 5, 7))
    A(fmt(0.0))
    A('*CONTACT_AUTOMATIC_SURFACE_TO_SURFACE')
    A('$ SSID = part 1 (tube near the plate), MSID = part 2 (plate), SSTYP = 3, MSTYP = 3 (part ids)')
    A(fmt(1, 2, 3, 3))
    A(fmt(FRIC, FRIC))
    A('$ card 3: defaults')
    A(fmt(1.0, 1.0))
    for sid, lst in ((1, bottom), (2, top), (3, sym_y)):
        A('*SET_NODE_LIST')
        A(fmt(sid))
        for i in range(0, len(lst), 8):
            A(fmt(*lst[i:i + 8]))
    A('$ bottom end z = 0: fixed')
    A('*BOUNDARY_SPC_SET')
    A(fmt(1, 0, 1, 1, 1, 1, 1, 1))
    A('$ symmetry plane z = L/2: u_z, rot_x, rot_y = 0')
    A('*BOUNDARY_SPC_SET')
    A(fmt(2, 0, 0, 0, 1, 1, 1, 0))
    A('$ symmetry plane y = 0: u_y, rot_x, rot_z = 0')
    A('*BOUNDARY_SPC_SET')
    A(fmt(3, 0, 0, 1, 0, 1, 0, 1))
    A('*BOUNDARY_PRESCRIBED_MOTION_RIGID')
    A(fmt(2, 1, 0, 1, -1.0))
    A('*DEFINE_CURVE')
    A(fmt(1))
    A(fmt(0.0, 0.0))
    A(fmt(T_RAMP, V))
    A(fmt(100.0, V))
    A('*NODE')
    for nid, x, y, z in nodes:
        A('%8d%16.6f%16.6f%16.6f' % (nid, x, y, z))
    A('*ELEMENT_SHELL')
    for e in elems:
        A('%8d%8d%8d%8d%8d%8d' % e)
    A('*END')
    d = os.path.join(root, job)
    if not os.path.isdir(d):
        os.makedirs(d)
    with open(os.path.join(d, job + '.k'), 'w') as f:
        f.write('\n'.join(L_) + '\n')
    return dict(job=job, h=h, t=t, fy=fy, n_el=len(elems), n_c=sum(1 for e in elems if e[1] == 1), nc=nc, nz=nz,
                end=endtim)


if __name__ == '__main__':
    here = os.path.dirname(os.path.abspath(__file__))
    root = os.path.join(here, 'runs')
    for j in jobs():
        r = write_job(j[0], j[1], j[2], j[3], j[4], root, l_over_d=j[5])
        print('%-16s h %5.1f t %6.2f fy %g  %6d shells (%d x %d, contact part %d)  end %.3f s'
              % (r['job'], r['h'], r['t'], r['fy'], r['n_el'], r['nc'], r['nz'], r['n_c'], r['end']))
