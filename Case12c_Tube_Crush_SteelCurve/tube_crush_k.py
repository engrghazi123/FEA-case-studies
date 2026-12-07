# -*- coding: utf-8 -*-
"""
Case 12 (S9) - Quasi-static axial crushing of thin-walled square steel tubes, LS-DYNA (explicit).
Benchmark (open access, CC BY 4.0): Y.I. Park, J.-S. Cho, J.-H. Kim, "Numerical and Experimental Investigation of
Quasi-Static Crushing Behaviors of Steel Tubular Structures", Materials 2022, 15(6), 2107, doi:10.3390/ma15062107.
  Table 1: specimens US-1..US-6 (L = 450 mm, b = 100 / 75 mm, t = 2.1-4.2 mm, ASTM A500 Grade A).
  Table 2: E, yield (0.2 %), tensile strength, strain at tensile strength per specimen.
  Table 4 / 7: measured peak force Pu and mean crushing force Pm.  Test speed 0.05 mm/s.
  Table 11 (their chosen Abaqus model): S4R, 5 mm mesh, first eigenmode imperfection 0.1 beta^2 t,
  beta = (b/t) sqrt(sigma_y/E), friction 0.08, fixed ends, perfectly plastic steel, E = 205 800 MPa, nu = 0.3.
HAND CHECK: Abramowicz & Jones (1984), square tube: P_m = 13.06 sigma_0 t^(5/3) b^(1/3), sigma_0 = (sigma_y + sigma_u)/2.

THIS MODEL (my choices are marked "my pick"):
  - tube mid-surface: square, side a = b - t, sharp corners (the paper gives no corner radius: my pick), L = 450 mm;
  - shells ELFORM = 16 (fully integrated), 5 through-thickness points, element size about 5 mm (paper: 5 mm);
    hourglass type 8 (warping stiffness for ELFORM 16);
  - imperfection: the local buckling shape of a square tube written directly into the nodes (no eigenvalue run):
    w = A sin(pi u / a) sin(pi z / lam), adjacent sides opposite sign, lam = L / n (n = round(L / a) half-waves),
    A = 0.1 beta^2 t as in the paper (my pick: analytic mode instead of the computed eigenmode);
  - steel: MAT_024. "PP" = perfectly plastic, sigma_y (paper's chosen model). "HD" = with hardening, my reconstruction:
    true stress/strain from the paper's sigma_u and strain at sigma_u, sigma_true = sigma_u (1 + e_u) at
    eps_p = ln(1 + e_u) - sigma_true / E, constant after that. No strain-rate effect (quasi-static test);
  - bottom row of nodes fixed; top row of nodes: x, y and rotations fixed, pushed down (z) with a velocity ramped to
    1000 mm/s in 10 ms, crushing 300 mm in total (2/3 of the length; my pick, the paper gives no crush length);
  - contact: automatic single surface, friction 0.08 (paper);
  - units: tonne, mm, s, N, MPa.
OUTPUT (text): glstat (energies), spcforc (reaction at the fixed bottom), bndout (force at the pushed top),
  nodout (top node), matsum; d3plot every 12.2 ms for pictures.
Usage: python tube_crush_k.py   -> writes runs/<job>/<job>.k for the jobs in jobs() (now: follow-up S9c, 3 Dec 2026;
  S9b: jobs_v3(); the first runs: jobs_v2()).
FOLLOW-UP S9b: soft contact (SOFT = 1) in all new runs; rounded corners (outer radius 2 t, my pick: a common value
  for cold-formed hollow sections) with the hardening steel; US1 2.5 mm mesh again with small mass scaling.
FOLLOW-UP S9c (3 Dec 2026): S9b with rounded corners gave 12-23 % less mean force than the tests. Idea: the corners of a
  cold-formed tube are stronger (cold work), the model gave them the flat-face yield. S9c = S9b rounded-corner models
  (_HD_R2) + a STRONGER CORNER ZONE (part 2): the corner arc plus 2 t into each flat side (my pick for the width of
  the cold-worked zone). Its yield f_yc is chosen so that the AVERAGE yield of the whole section equals the EN 1993-1-3
  (Sec. 3.2.2) average yield of a cold-formed section:
      f_ya = f_yb + (f_u - f_yb) k n t^2 / A_g,   k = 7 (roll forming), n = 4 (four 90-degree corners),
      f_ya <= (f_u + f_yb) / 2;   A_g = gross area;   f_yc = f_yb + (f_ya - f_yb) A_g / A_corner (A_corner from the mesh)
  with f_yb, f_u = the paper's coupon values (my pick: they are used as the basic material values). Corner steel: yield
  f_yc, then the same hardening as the flat steel up to max(f_yc, true tensile strength) (my pick: cold work raises the
  yield, not the tensile strength).
"""
# Case 12c (S17, 4 Dec 2026) copy of the Case 12b generator. Only change: the STEEL CURVE AFTER THE TENSILE STRENGTH.
#   Why: in Case 12/12b the true stress-strain curve is FLAT after the true tensile strength (true plastic strain about
#   0.19), but in the folds the steel reaches plastic strains of 0.5-1.9. Real steel keeps hardening there. S17 ("HX")
#   continues the curve with a power law through the true tensile strength:
#       sigma = sigma_u,true (eps_p / eps_p,u)^n,  n = ln(1 + e_u)   (Hollomon; its slope at the tensile strength is about
#       sigma, as the Considere necking condition needs), up to eps_p = 2. Corner zone: the same, never below f_yc.
#   Everything else as Case 12b (rounded corners 2 t, stronger corner zone, top trigger imperfection).
# Case 12b (S16, 4 Dec 2026) copy of the Case 12 generator. Only change: a TRIGGER imperfection.
#   Why: the test photos (Park et al. 2022, Fig. 27 and 28) show the first fold at the pushed TOP end, the folds then
#   stacking downwards. In S9c (same imperfection size along the whole tube) the first fold formed near mid-height.
#   S16 = S9c model (rounded corners 2 t + stronger corner zone) with the imperfection at full size (0.1 beta^2 t) only
#   in the half-wave next to the pushed top end, and TRIGGER_REST x that size in the rest of the tube (my pick: 0.25).
from __future__ import print_function
import os, math

E, NU, RHO = 205800.0, 0.3, 7.85e-9
L = 450.0
FRIC = 0.08
V = 1000.0            # mm/s
T_RAMP = 0.010        # s
CRUSH = 300.0         # mm
END = T_RAMP / 2.0 + (CRUSH - V * T_RAMP / 2.0) / V
# Paper Table 1 and Table 2: b, t, E, sigma_y, sigma_u, e_u ; Table 4: measured Pu, Pm (kN)
SPEC = {
    'US1': (100.0, 2.2, 286.1, 351.9, 0.210, 231.3, 60.6),
    'US2': (100.0, 2.8, 310.8, 363.3, 0.177, 337.1, 101.0),
    'US3': (100.0, 3.0, 299.3, 351.2, 0.178, 361.6, 106.2),
    'US4': (100.0, 4.2, 366.8, 450.8, 0.183, 626.0, 271.6),
    'US5': (75.0, 2.1, 328.5, 399.4, 0.187, 193.1, 59.0),
    'US6': (75.0, 3.2, 427.6, 477.2, 0.125, 404.7, 148.4),
}


TRIGGER_REST = 0.25


def jobs():
    """Case 12c (S17): as Case 12b (S16) but with the steel curve 'HX' (hardening continued after the tensile strength).
    Case 12b (S16): the S9c models (rounded corners 2 t + stronger corner zone) with a top trigger imperfection.
    Tuple as in S9c + trigger factor for the rest of the tube."""
    out = []
    for s_ in sorted(SPEC):
        out.append((s_ + '_HX_R2CT', s_, 'HX', 5.0, END, 2.0, True, 0.0, True, TRIGGER_REST))
    return out


def jobs_v3():
    """Follow-up S9b (3 Dec 2026). Tuple: job, specimen, steel, mesh, end time, outer corner radius / t, soft contact, DT2MS."""
    out = []
    out.append(('US4_PP_S', 'US4', 'PP', 5.0, END, 0.0, True, 0.0))        # re-run: soft contact (energy error before)
    out.append(('US6_PP_S', 'US6', 'PP', 5.0, END, 0.0, True, 0.0))
    out.append(('US1_PP_M2p5_S', 'US1', 'PP', 2.5, END, 0.0, True, -3.0e-7))  # mesh check again: soft contact + small mass scaling
    for s_ in sorted(SPEC):
        out.append((s_ + '_HD_R2', s_, 'HD', 5.0, END, 2.0, True, 0.0))   # rounded corners, outer radius 2 t
    out.append(('US1_HD_R2_TEST', 'US1', 'HD', 5.0, 0.003, 2.0, True, 0.0))
    return out


def jobs_v2():
    out = []
    for s in sorted(SPEC):
        out.append((s + '_PP', s, 'PP', 5.0, END, 0.0, False, 0.0))
    for s in sorted(SPEC):
        out.append((s + '_HD', s, 'HD', 5.0, END, 0.0, False, 0.0))
    out.append(('US1_PP_M2p5', 'US1', 'PP', 2.5, END, 0.0, False, 0.0))
    out.append(('US1_PP_TEST', 'US1', 'PP', 5.0, 0.003, 0.0, False, 0.0))
    return out


def fmt(*v):
    return ', '.join(('%.6g' % x) if isinstance(x, float) else str(x) for x in v)


def perimeter(a, t, h, rc):
    """Mid-surface perimeter points, counter-clockwise seen from +z: (x, y, nx, ny, imperfection factor).
    rc = outer corner radius / t (0 = sharp corners). Imperfection factor: sign * sin(pi u / flat width) on the flat
    parts (adjacent sides opposite sign), 0 at corners."""
    N = [(0.0, -1.0), (1.0, 0.0), (0.0, 1.0), (-1.0, 0.0)]
    T = [(1.0, 0.0), (0.0, 1.0), (-1.0, 0.0), (0.0, -1.0)]
    rm = rc * t - 0.5 * t if rc > 0 else 0.0
    hf = 0.5 * a - rm
    nf = max(2, int(round(2.0 * hf / h)))
    nc = max(2, int(round(0.5 * math.pi * rm / h))) if rm > 0 else 0
    pts = []
    for s_ in range(4):
        nx, ny = N[s_]
        tx, ty = T[s_]
        sg = 1.0 if s_ % 2 == 0 else -1.0
        for i in range(nf):
            u = 2.0 * hf * i / nf
            pts.append((nx * 0.5 * a + tx * (u - hf), ny * 0.5 * a + ty * (u - hf), nx, ny,
                        sg * math.sin(math.pi * u / (2.0 * hf)), min(u, 2.0 * hf - u) if rm > 0 else 1e9))
        if nc:
            cx, cy = (nx + tx) * hf, (ny + ty) * hf
            for i in range(nc):
                th = 0.5 * math.pi * i / nc
                rx, ry = math.cos(th) * nx + math.sin(th) * tx, math.cos(th) * ny + math.sin(th) * ty
                pts.append((cx + rm * rx, cy + rm * ry, rx, ry, 0.0, -1.0))
    return pts, nf, nc, rm



def hx_points(fy0, su, eu):
    """S17 steel curve (plastic strain, true stress): linear to the true tensile strength, then Hollomon to eps_p = 2."""
    st = su * (1.0 + eu)
    ep = math.log(1.0 + eu) - st / E
    n = math.log(1.0 + eu)
    eps = [0.0, ep] + [v for v in (0.3, 0.5, 0.75, 1.0, 1.5, 2.0) if v > ep * 1.2]
    sig = [fy0, max(st, fy0)] + [max(st * (v / ep) ** n, fy0) for v in eps[2:]]
    return eps[:8], sig[:8]

def write_job(job, spec, mat, h, endtim, root, rc=0.0, soft=False, dt2ms=0.0, corner=False, trigger=None):
    b, t, sy, su, eu, pu, pm = SPEC[spec]
    a = b - t
    m = max(2, int(round(L / h)))          # elements along the length
    nhw = max(1, int(round(L / a)))        # half-waves of the imperfection along the length
    lam = L / nhw
    beta = (b / t) * math.sqrt(sy / E)
    amp = 0.1 * beta * beta * t
    pts, nf, nc, rm = perimeter(a, t, h, rc)
    nper = len(pts)
    nodes = []
    for j in range(m + 1):
        z = L * j / m
        sz = math.sin(math.pi * z / lam)
        if trigger is not None and z < L - lam - 1e-6:
            sz *= trigger                    # S16: smaller imperfection away from the pushed top end
        for k, (x, y, nx, ny, f, dc) in enumerate(pts):
            w = amp * f * sz
            nodes.append((j * nper + k + 1, x + w * nx, y + w * ny, z))
    # part of each element around the perimeter: 2 = corner zone (corner arc + 2 t into each flat side), else 1
    seg_part, seg_len = [], []
    for k in range(nper):
        p, q = pts[k], pts[(k + 1) % nper]
        ln = math.hypot(q[0] - p[0], q[1] - p[1])
        if p[5] < 0 and q[5] < 0:
            dmid = -1.0                                     # both ends on the corner arc
        else:
            dmid = 0.5 * (max(p[5], 0.0) + max(q[5], 0.0))  # distance of the element middle from the corner arc
        seg_part.append(2 if (corner and dmid <= 2.0 * t) else 1)
        seg_len.append(ln)
    A_g = sum(seg_len) * t
    A_c = sum(l_ for l_, p_ in zip(seg_len, seg_part) if p_ == 2) * t
    elems = []
    for j in range(m):
        for k in range(nper):
            n1 = j * nper + k + 1
            n2 = j * nper + (k + 1) % nper + 1
            elems.append((j * nper + k + 1, n1, n2, n2 + nper, n1 + nper, seg_part[k]))
    fya = fyc = None
    if corner:
        fya = min(sy + (su - sy) * 7.0 * 4.0 * t * t / A_g, 0.5 * (su + sy))
        fyc = sy + (fya - sy) * A_g / A_c
    bottom = list(range(1, nper + 1))
    top = list(range(m * nper + 1, (m + 1) * nper + 1))
    topnode = m * nper + 1                       # a corner node at the top
    d3dt = endtim / 25.0
    hdt = min(1.0e-4, endtim / 300.0)
    L_ = []
    A = L_.append
    A('*KEYWORD')
    A('*TITLE')
    A('%s  square tube %g x %g mm, L %g mm, %s steel, mesh %g mm, outer corner radius %g t, soft contact %s, DT2MS %g (Case 12 / S9)' % (job, b, t, L, mat, h, rc, soft, dt2ms))
    if corner:
        A('$ S9c corner zone (part 2): A_g = %.1f mm2, A_corner = %.1f mm2 (%.1f %%); EN 1993-1-3 f_ya = %.1f MPa -> corner yield f_yc = %.1f MPa (flat %.1f MPa)'
          % (A_g, A_c, 100.0 * A_c / A_g, fya, fyc, sy))
    A('$ imperfection amplitude 0.1 beta^2 t = %.4f mm, beta = %.4f, %d half-waves of %.2f mm' % (amp, beta, nhw, lam))
    A('$ hand check Abramowicz & Jones 1984: Pm = 13.06 s0 t^(5/3) b^(1/3) = %.1f kN; test Pu = %.1f kN, Pm = %.1f kN'
      % (13.06 * 0.5 * (sy + su) * t ** (5.0 / 3.0) * b ** (1.0 / 3.0) / 1000.0, pu, pm))
    A('*CONTROL_TERMINATION')
    A(fmt(endtim))
    A('*CONTROL_TIMESTEP')
    if dt2ms:
        A('$ DTINIT, TSSFAC, ISDO, TSLIMT, DT2MS (negative: mass added only to elements whose time step is below |DT2MS|)')
        A(fmt(0.0, 0.9, 0, 0.0, dt2ms))
    else:
        A(fmt(0.0, 0.9))
    A('*CONTROL_ENERGY')
    A(fmt(2, 2, 2, 2))
    A('*CONTROL_HOURGLASS')
    A(fmt(8, 0.1))
    A('*DATABASE_GLSTAT')
    A(fmt(hdt, 3))
    A('*DATABASE_MATSUM')
    A(fmt(hdt, 3))
    A('*DATABASE_SPCFORC')
    A(fmt(hdt, 3))
    A('*DATABASE_BNDOUT')
    A(fmt(hdt, 3))
    A('*DATABASE_NODOUT')
    A(fmt(hdt, 3))
    A('*DATABASE_HISTORY_NODE')
    A(fmt(topnode))
    A('*DATABASE_BINARY_D3PLOT')
    A(fmt(d3dt))
    A('*PART')
    A('tube')
    A(fmt(1, 1, 1, 0, 1))
    A('*SECTION_SHELL')
    A(fmt(1, 16, 0.833333, 5))
    A(fmt(t, t, t, t))
    A('*HOURGLASS')
    A(fmt(1, 8, 0.1))
    A('*MAT_PIECEWISE_LINEAR_PLASTICITY')
    if mat == 'PP':
        A(fmt(1, RHO, E, NU, sy, 0.0))
        A(fmt(0.0, 0.0, 0, 0, 0.0))
        A('$ cards 3 and 4 (EPS, ES) empty: perfectly plastic with SIGY, ETAN = 0')
        A(fmt(0.0))
        A(fmt(0.0))
    elif mat == 'HX':
        eps, sig = hx_points(sy, su, eu)
        A(fmt(1, RHO, E, NU, sy, 0.0))
        A(fmt(0.0, 0.0, 0, 0, 0.0))
        A('$ S17: true stress keeps rising after the tensile strength (Hollomon), cards 3-4 = EPS1-8, ES1-8')
        A(fmt(*eps))
        A(fmt(*sig))
    else:
        st = su * (1.0 + eu)
        ep = math.log(1.0 + eu) - st / E
        A(fmt(1, RHO, E, NU, sy, 0.0))
        A(fmt(0.0, 0.0, 0, 0, 0.0))
        A(fmt(0.0, ep, 2.0))
        A(fmt(sy, st, st))
    if corner:
        A('*PART')
        A('corner zone (cold-formed, stronger)')
        A(fmt(2, 1, 2, 0, 1))
        A('*MAT_PIECEWISE_LINEAR_PLASTICITY')
        A(fmt(2, RHO, E, NU, fyc, 0.0))
        A(fmt(0.0, 0.0, 0, 0, 0.0))
        if mat == 'HX':
            eps, sig = hx_points(fyc, su, eu)
            A(fmt(*eps))
            A(fmt(*sig))
        else:
            st = su * (1.0 + eu)
            ep = math.log(1.0 + eu) - st / E
            A(fmt(0.0, ep, 2.0))
            A(fmt(fyc, max(st, fyc), max(st, fyc)))
    A('*CONTACT_AUTOMATIC_SINGLE_SURFACE')
    A(fmt(1, 0, 2, 0))
    A(fmt(FRIC, FRIC))
    A('$ card 3 (SFS, SFM, SST, MST, ...): defaults')
    A(fmt(1.0, 1.0))
    if soft:
        A('$ optional card A: SOFT = 1 (soft constraint contact, against the negative contact energy seen in US4_PP)')
        A(fmt(1))
    A('*SET_PART_LIST')
    A(fmt(1))
    A(fmt(1, 2) if corner else fmt(1))
    for sid, lst in ((1, bottom), (2, top)):
        A('*SET_NODE_LIST')
        A(fmt(sid))
        for i in range(0, len(lst), 8):
            A(fmt(*lst[i:i + 8]))
    A('*BOUNDARY_SPC_SET')
    A(fmt(1, 0, 1, 1, 1, 1, 1, 1))
    A('*BOUNDARY_SPC_SET')
    A(fmt(2, 0, 1, 1, 0, 1, 1, 1))
    A('*BOUNDARY_PRESCRIBED_MOTION_SET')
    A(fmt(2, 3, 0, 1, -1.0))
    A('*DEFINE_CURVE')
    A(fmt(1))
    A(fmt(0.0, 0.0))
    A(fmt(T_RAMP, V))
    A(fmt(10.0, V))
    A('*NODE')
    for nid, x, y, z in nodes:
        A('%8d%16.6f%16.6f%16.6f' % (nid, x, y, z))
    A('*ELEMENT_SHELL')
    for e in elems:
        A('%8d%8d%8d%8d%8d%8d' % (e[0], e[5], e[1], e[2], e[3], e[4]))
    A('*END')
    d = os.path.join(root, job)
    if not os.path.isdir(d):
        os.makedirs(d)
    with open(os.path.join(d, job + '.k'), 'w') as f:
        f.write('\n'.join(L_) + '\n')
    return dict(job=job, n_el=len(elems), n_nd=len(nodes), amp=amp, nhw=nhw, end=endtim, nf=nf, nc=nc, rm=rm,
                A_g=A_g, A_c=A_c, fya=fya, fyc=fyc, sy=sy)


if __name__ == '__main__':
    here = os.path.dirname(os.path.abspath(__file__))
    root = os.path.join(here, 'runs')
    for j in jobs():
        r = write_job(j[0], j[1], j[2], j[3], j[4], root, rc=j[5], soft=j[6], dt2ms=j[7], corner=(len(j) > 8 and j[8]),
                      trigger=(j[9] if len(j) > 9 else None))
        print('%-15s %6d shells  flat %d + corner %d el/side (corner mid radius %.2f mm)  imperfection %.3f mm, %d half-waves, end %.4f s'
              % (r['job'], r['n_el'], r['nf'], r['nc'], r['rm'], r['amp'], r['nhw'], r['end']))
        if r['fyc']:
            print('    corner zone %.1f %% of the section; f_yb %.1f, EN 1993-1-3 f_ya %.1f, corner f_yc %.1f MPa'
                  % (100.0 * r['A_c'] / r['A_g'], r['sy'], r['fya'], r['fyc']))
