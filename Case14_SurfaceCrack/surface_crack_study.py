# -*- coding: utf-8 -*-
"""
Case 14 - Semi-elliptical SURFACE CRACK in a plate: stress intensity factor K along the crack front from Abaqus,
compared with the Newman-Raju (1981) equation (tension and bending).

WHAT THE SCRIPT DOES (run with:  abaqus python surface_crack_study.py   - no Abaqus/CAE needed)
  1. Writes the Abaqus input file of a QUARTER model of a flat plate with a semi-elliptical surface crack
     (depth a, half-length c at the surface). Two symmetry planes: the crack plane (y = 0) and the plane through the
     deepest point (x = 0). The mesh is made by the script itself: a structured mesh of 20-node bricks (C3D20R) built
     around the crack front in "elliptic" coordinates, very small elements at the front, larger far away.
  2. Two load steps: (1) remote tension sigma_t on the plate end, (2) remote bending sigma_b (linear through the
     thickness, + at the cracked surface). Abaqus computes J (domain integral, 6 contours) and K_I along the front.
  3. Compares K_I at every front node with Newman & Raju (1981), Eng. Fract. Mech. 15, 185-192:
        K = (sigma_t + H sigma_b) sqrt(pi a / Q) F(a/c, a/t, c/b, phi),    phi = parametric angle of the ellipse
        (phi = 0 at the plate surface, 90 deg at the deepest point), valid for 0 < a/c <= 1, a/t < 0.8, c/b < 0.5,
        stated accuracy about +-5 %.
  4. Writes results_crack3d/front_results.csv (every front node), results_crack3d/summary.csv (one line per run)
     and results_crack3d/run_log.txt.

UNITS: mm, N, MPa.  K in MPa*sqrt(mm).
"""
from __future__ import print_function
import os
import re
import math
import subprocess
import time

# =====================================================================
# SETTINGS
# =====================================================================
T = 20.0              # plate thickness t, mm
SIG_T = 100.0         # remote tension, MPa
SIG_B = 100.0         # remote bending stress (outer fibre), MPa
E_MOD = 210000.0
NU = 0.3
WIDTH_FACTOR = 5.0    # half-width b = WIDTH_FACTOR * c (keeps c/b = 0.2)
HEIGHT_FACTOR = 5.0   # half-height h (crack plane to loaded end) = HEIGHT_FACTOR * c, at least 2.5 t
N_CONTOURS = 6
# mesh (numbers of 20-node elements); 'm' = normal mesh, 'c' = coarse, 'f' = fine (mesh check)
MESHES = {
    'c': dict(nphi=12, nin=8, nout=14, ny=14, h0=0.04),
    'm': dict(nphi=18, nin=10, nout=18, ny=18, h0=0.02),
    'f': dict(nphi=26, nin=14, nout=24, ny=24, h0=0.01),
}
# main results with the fine mesh 'f' (the normal mesh 'm' was not fine enough near the surface for long cracks,
# a/c = 0.2); mesh check with 'c', 'm' and 'f' for the middle shape and for the hardest shape
RUNS = [(ac, at, 'f') for ac in (0.2, 0.5, 1.0) for at in (0.2, 0.5, 0.8)] + \
    [(0.5, 0.5, 'c'), (0.5, 0.5, 'm'), (0.2, 0.8, 'c'), (0.2, 0.8, 'm')]
WORK_DIR = os.environ.get('SC_WORK', 'results_crack3d')
NUM_CPUS = int(os.environ.get('SC_CPUS', '4'))
ONLY = os.environ.get('SC_ONLY', '').strip()        # e.g. "SC_ac050_at050_m" to run one job (test)
ABQ = os.environ.get('ABQ_CMD', 'abaqus')
# =====================================================================


def log(msg):
    print(msg)
    with open('run_log.txt', 'a') as f:
        f.write(msg + '\n')


# ---------------------------------------------------------------------
# Newman-Raju (1981), surface crack in a finite plate, 0 < a/c <= 1
# ---------------------------------------------------------------------
def newman_raju(a, c, t, b, phi):
    ac, at = a / c, a / t
    q = 1.0 + 1.464 * ac ** 1.65
    m1 = 1.13 - 0.09 * ac
    m2 = -0.54 + 0.89 / (0.2 + ac)
    m3 = 0.5 - 1.0 / (0.65 + ac) + 14.0 * (1.0 - ac) ** 24
    g = 1.0 + (0.1 + 0.35 * at * at) * (1.0 - math.sin(phi)) ** 2
    fphi = (ac * ac * math.cos(phi) ** 2 + math.sin(phi) ** 2) ** 0.25
    fw = (1.0 / math.cos(math.pi * c / (2.0 * b) * math.sqrt(at))) ** 0.5
    F = (m1 + m2 * at ** 2 + m3 * at ** 4) * g * fphi * fw
    p = 0.2 + ac + 0.6 * at
    h1 = 1.0 - 0.34 * at - 0.11 * ac * at
    g1 = -1.22 - 0.12 * ac
    g2 = 0.55 - 1.05 * ac ** 0.75 + 0.47 * ac ** 1.5
    h2 = 1.0 + g1 * at + g2 * at * at
    H = h1 + (h2 - h1) * math.sin(phi) ** p
    base = math.sqrt(math.pi * a / q) * F
    return base, H * base          # K per unit tension stress, K per unit bending stress


# ---------------------------------------------------------------------
# Mesh
# ---------------------------------------------------------------------
def graded(n, h0, total=1.0, growth=None):
    """n segment lengths, the first one h0 (fraction of total), growing geometrically, sum = total."""
    if n == 1:
        return [total]
    lo, hi = 1.0, 3.0
    for _ in range(200):                     # find the growth ratio r with h0 (r^n - 1)/(r - 1) = 1
        r = 0.5 * (lo + hi)
        s = h0 * (r ** n - 1.0) / (r - 1.0)
        if s > 1.0:
            hi = r
        else:
            lo = r
    seg = [h0 * r ** i for i in range(n)]
    k = total / sum(seg)
    return [v * k for v in seg]


def half_points(seg):
    """Grid coordinates at corner AND mid-side positions: 0, s1/2, s1, s1 + s2/2, ..."""
    pts = [0.0]
    x = 0.0
    for d in seg:
        pts.append(x + 0.5 * d)
        x += d
        pts.append(x)
    return pts


def write_input(name, a, c, mesh):
    m = MESHES[mesh]
    b = WIDTH_FACTOR * c
    h = max(HEIGHT_FACTOR * c, 2.5 * T)
    nphi, nin, nout, ny, h0 = m['nphi'], m['nin'], m['nout'], m['ny'], m['h0']
    # parameter grids: s in [0, 1] inside the crack (fine near 1), s in [1, 2] outside (fine near 1)
    s_in = [1.0 - v for v in reversed(half_points(graded(nin, h0)))]
    s_out = [1.0 + v for v in half_points(graded(nout, h0))]
    S = s_in + s_out[1:]                                  # 4*... points, front at index 2*nin
    i_front = 2 * nin
    P = [0.5 * math.pi * v for v in half_points([1.0 / nphi] * nphi)]   # phi from 0 (surface) to 90 deg
    Y = half_points(graded(ny, h0 * a / h))              # y from 0 (crack plane) to h
    Y = [v * h for v in Y]
    # outer boundary point for each phi: the point (b cos phi, t sin phi) pushed out to the edge of the b x t rectangle
    # (phi < 45 deg ends on the side x = b, phi > 45 deg on the back face z = t)
    def outer(phi):
        cs, sn = math.cos(phi), math.sin(phi)
        k = min(1.0 / cs if cs > 1e-12 else 1e30, 1.0 / sn if sn > 1e-12 else 1e30)
        return b * cs * k, T * sn * k

    # outside the crack: first a layer of thickness d along the outward normal of the ellipse (elements square to
    # the front), then a straight blend to the outer boundary
    d = min(0.5 * a, 0.45 * (T - a))
    # part of the s range used by the normal layer: put its end exactly on an element boundary (corner grid line),
    # so that no element has the bend of the mapping inside it (that gave negative volumes)
    ks = [k for k in range(i_front + 2, len(S) - 2, 2)]
    k_end = min(ks, key=lambda k: abs((S[k] - 1.0) - d / a))
    lam = S[k_end] - 1.0

    def xz(s, phi):
        ex, ez = c * math.cos(phi), a * math.sin(phi)
        if s <= 1.0:
            return s * ex, s * ez
        nx, nz = math.cos(phi) / c, math.sin(phi) / a
        ln = math.hypot(nx, nz)
        nx, nz = nx / ln, nz / ln
        w = s - 1.0
        if w <= lam:
            return ex + w / lam * d * nx, ez + w / lam * d * nz
        px, pz = ex + d * nx, ez + d * nz
        ox, oz = outer(phi)
        u = (w - lam) / (1.0 - lam)
        return px + u * (ox - px), pz + u * (oz - pz)

    ni, nj, nk = len(S), len(P), len(Y)
    nid = {}
    nodes = []

    def node(i, j, k):
        if i == 0:
            j = 0                                     # s = 0: all phi meet at x = z = 0 (collapsed elements)
        key = (i, j, k)
        if key not in nid:
            x, z = xz(S[i], P[j])
            nid[key] = len(nodes) + 1
            nodes.append((nid[key], x, Y[k], z))
        return nid[key]

    # 20-node brick, local axes (xi, eta, zeta) = (phi, s, y); offsets in half-grid units
    corner = [(0, 0, 0), (2, 0, 0), (2, 2, 0), (0, 2, 0), (0, 0, 2), (2, 0, 2), (2, 2, 2), (0, 2, 2)]
    mid = [(1, 0, 0), (2, 1, 0), (1, 2, 0), (0, 1, 0), (1, 0, 2), (2, 1, 2), (1, 2, 2), (0, 1, 2),
           (0, 0, 1), (2, 0, 1), (2, 2, 1), (0, 2, 1)]
    elems = []
    top, flip = [], None
    for i in range(0, ni - 1, 2):
        for j in range(0, nj - 1, 2):
            for k in range(0, nk - 1, 2):
                if flip is None:                       # check the orientation once (positive volume)
                    p = [xz(S[i + di], P[j + dj]) for (dj, di) in ((0, 2), (2, 2), (0, 4))]
                    e1 = (p[1][0] - p[0][0], p[1][1] - p[0][1])   # along phi
                    e2 = (p[2][0] - p[0][0], p[2][1] - p[0][1])   # along s
                    # (x, y, z) with y up: det[e_phi, e_s, e_y] = e_phi . (e_s x e_y)
                    det = e1[0] * (-e2[1]) + e1[1] * e2[0]
                    flip = det < 0
                ids = []
                for (dj, di, dk) in corner + mid:
                    if flip:
                        di, dj = dj, di                 # swap xi and eta
                    ids.append(node(i + di, j + dj, k + dk))
                eid = len(elems) + 1
                elems.append((eid, ids))
                if k + 2 == nk - 1:
                    zc = 0.25 * sum(xz(S[i + di], P[j + dj])[1] for di in (0, 2) for dj in (0, 2))
                    top.append((eid, zc))
    # node sets
    lig = sorted(set(nid[q] for q in nid if q[2] == 0 and q[0] >= i_front))
    xsym = sorted(set(nid[q] for q in nid if q[1] == nj - 1 or q[0] == 0))
    zfix = [nid[(ni - 1, nj - 1, nk - 1)]]
    # every node along the front (corner AND mid-side nodes: needed for 20-node elements), phi = 0 ... 90 deg
    front = [nid[(i_front, j, 0)] for j in range(nj)]
    phis = [P[j] for j in range(nj)]
    L = ['*Heading', '%s: quarter plate with a surface crack a = %.3f, c = %.3f, t = %.1f, b = %.1f, h = %.1f mm (Case 14)'
         % (name, a, c, T, b, h), '*Node']
    L += ['%d, %.6f, %.6f, %.6f' % n for n in nodes]
    L.append('*Element, type=C3D20R, elset=ALL')
    for eid, ids in elems:
        L.append('%d, %s,' % (eid, ', '.join(str(v) for v in ids[:15])))
        L.append(', '.join(str(v) for v in ids[15:]))

    def nset(nm, ids):
        out = ['*Nset, nset=%s' % nm]
        for q in range(0, len(ids), 12):
            out.append(', '.join(str(v) for v in ids[q:q + 12]))
        return out
    L += nset('LIG', lig) + nset('XSYM', xsym) + nset('ZFIX', zfix)
    for n_, fn in enumerate(front):
        L += nset('F%03d' % (n_ + 1), [fn])
    L += ['*Elset, elset=TOP'] + [', '.join(str(e) for e, _ in top[q:q + 12]) for q in range(0, len(top), 12)]
    L += ['*Material, name=STEEL', '*Elastic', '%g, %g' % (E_MOD, NU), '*Solid Section, elset=ALL, material=STEEL']
    L += ['*Boundary', 'LIG, 2, 2', 'XSYM, 1, 1', 'ZFIX, 3, 3']

    def contour(step):
        out = []
        for typ, nm in (('J', 'J'), ('K FACTORS', 'K')):
            out.append('*Contour Integral, crack name=%s%d, contours=%d, symm, type=%s' % (nm, step, N_CONTOURS, typ))
            for n_, ph in enumerate(phis):
                qx, qz = math.cos(ph) / c, math.sin(ph) / a      # outward normal of the ellipse (crack growth direction)
                ln = math.hypot(qx, qz)
                out.append('F%03d, %.6f, 0., %.6f' % (n_ + 1, qx / ln, qz / ln))
        return out
    # step 1: tension; step 2: bending (stress + at the cracked surface z = 0, - at z = t)
    L += ['*Step, name=Tension, nlgeom=NO', '*Static', '1., 1., 1e-05, 1.',
          '*Dload', 'TOP, P2, %g' % (-SIG_T),
          '*Output, field, variable=PRESELECT', '*Output, history, frequency=1'] + contour(1) + ['*End Step']
    L += ['*Step, name=Bending, nlgeom=NO', '*Static', '1., 1., 1e-05, 1.', '*Dload, op=NEW']
    L += ['%d, P2, %.4f' % (e, -SIG_B * (1.0 - 2.0 * zc / T)) for e, zc in top]
    L += ['*Output, field, variable=PRESELECT', '*Output, history, frequency=1'] + contour(2) + ['*End Step']
    with open(name + '.inp', 'w') as f:
        f.write('\n'.join(L) + '\n')
    return dict(n_el=len(elems), n_nd=len(nodes), phis=phis, b=b, h=h, flip=flip)


# ---------------------------------------------------------------------
# Run and read results
# ---------------------------------------------------------------------
def run(name):
    if os.path.exists(name + '.odb') and os.path.exists(name + '.sta'):
        with open(name + '.sta') as f:
            if 'COMPLETED SUCCESSFULLY' in f.read().upper():
                return True, 0.0
    t0 = time.time()
    cmd = '"%s" job=%s cpus=%d interactive ask_delete=OFF' % (ABQ, name, NUM_CPUS) if ABQ != 'abaqus' \
        else 'abaqus job=%s cpus=%d interactive ask_delete=OFF' % (name, NUM_CPUS)
    subprocess.call(cmd, shell=True)
    ok = False
    if os.path.exists(name + '.sta'):
        with open(name + '.sta') as f:
            ok = 'COMPLETED SUCCESSFULLY' in f.read().upper()
    return ok, time.time() - t0


def read_front(name):
    """{(step, 'J' or 'K1', front point number): {contour: value}} from the .odb history output."""
    from odbAccess import openOdb
    odb = openOdb(name + '.odb', readOnly=True)
    out, other = {}, []
    try:
        for step_name, sno in (('Tension', 1), ('Bending', 2)):
            st = odb.steps[step_name]
            for rk in st.historyRegions.keys():
                hr = st.historyRegions[rk]
                for key in hr.historyOutputs.keys():
                    mc = re.search(r'Contour_(\d+)', key)
                    mf = re.search(r'F(\d{3})', key.upper())
                    if not (mc and mf) or not (key.startswith('J at') or key.startswith('K1 at')):
                        other.append(key)
                        continue
                    kind = 'J' if key.startswith('J at') else 'K1'
                    out.setdefault((sno, kind, int(mf.group(1))), {})[int(mc.group(1))] = hr.historyOutputs[key].data[-1][1]
        if not out:
            log('    history output names found: ' + '; '.join(sorted(set(other))[:12]))
    finally:
        odb.close()
    return out


def main():
    if not os.path.isdir(WORK_DIR):
        os.makedirs(WORK_DIR)
    os.chdir(WORK_DIR)
    log('=' * 100)
    log('Case 14 surface crack study started %s, %d cores' % (time.strftime('%Y-%m-%d %H:%M'), NUM_CPUS))
    rows_front, rows_sum = [], []
    for ac, at, mesh in RUNS:
        a = at * T
        c = a / ac
        name = 'SC_ac%03d_at%03d_%s' % (round(ac * 100), round(at * 100), mesh)
        if ONLY and name != ONLY:
            continue
        info = write_input(name, a, c, mesh)
        log('%s: a = %.2f, c = %.2f mm, %d elements, %d nodes' % (name, a, c, info['n_el'], info['n_nd']))
        ok, wall = run(name)
        if not ok:
            log('    job failed - see %s.dat / .msg' % name)
            rows_sum.append('%s,%g,%g,%s,,,,,,%.0f,FAILED' % (name, ac, at, mesh, wall))
            continue
        res = read_front(name)
        errs = {1: [], 2: []}
        kmax = {1: 0.0, 2: 0.0}
        for ph in info['phis']:
            kt_, kb_ = newman_raju(a, c, T, info['b'], ph)
            kmax[1] = max(kmax[1], abs(kt_) * SIG_T)
            kmax[2] = max(kmax[2], abs(kb_) * SIG_B)
        for n_, ph in enumerate(info['phis']):
            kt_nr, kb_nr = newman_raju(a, c, T, info['b'], ph)
            line = [name, '%g' % ac, '%g' % at, mesh, '%d' % (n_ + 1), '%.2f' % math.degrees(ph)]
            for sno, ref in ((1, kt_nr * SIG_T), (2, kb_nr * SIG_B)):
                jv = res.get((sno, 'J', n_ + 1), {})
                kv = res.get((sno, 'K1', n_ + 1), {})
                cs = sorted(c_ for c_ in jv if c_ >= 2)          # contour 1 is skipped (least accurate)
                jm = sum(jv[c_] for c_ in cs) / len(cs) if cs else float('nan')
                kj = math.sqrt(E_MOD * abs(jm) / (1.0 - NU * NU)) if cs else float('nan')
                ck = sorted(c_ for c_ in kv if c_ >= 2)
                k1 = sum(kv[c_] for c_ in ck) / len(ck) if ck else float('nan')
                err = 100.0 * (k1 / ref - 1.0) if (ck and abs(ref) > 1e-9) else float('nan')
                errm = 100.0 * (k1 - ref) / kmax[sno] if ck else float('nan')   # in % of the largest K along the front
                if ck:
                    errs[sno].append(errm)
                line += ['%.4f' % jm, '%.2f' % kj, '%.2f' % k1, '%.2f' % ref, '%.2f' % err, '%.2f' % errm]
            rows_front.append(','.join(line))
        s = []
        for sno in (1, 2):
            e = errs[sno]
            s += ['%.2f' % min(e), '%.2f' % max(e)] if e else ['', '']
        rows_sum.append('%s,%g,%g,%s,%d,%s,%.0f,OK' % (name, ac, at, mesh, info['n_el'], ','.join(s), wall))
        log('    done in %.0f s; K1 - Newman-Raju, in %% of the largest K on the front: tension %s %%, bending %s %%'
            % (wall, '/'.join(s[:2]), '/'.join(s[2:])))
    with open('front_results.csv', 'w') as f:
        f.write('job,a_over_c,a_over_t,mesh,front_point,phi_deg,'
                'J_tension,K_from_J_tension,K1_tension,K_NR_tension,K1_vs_NR_tension_pct,K1_minus_NR_tension_pct_of_max,'
                'J_bending,K_from_J_bending,K1_bending,K_NR_bending,K1_vs_NR_bending_pct,K1_minus_NR_bending_pct_of_max\n')
        f.write('\n'.join(rows_front) + '\n')
    with open('summary.csv', 'w') as f:
        f.write('job,a_over_c,a_over_t,mesh,elements,tension_diff_min_pct_of_max,tension_diff_max_pct_of_max,'
                'bending_diff_min_pct_of_max,bending_diff_max_pct_of_max,wall_time_s,status\n')
        f.write('\n'.join(rows_sum) + '\n')
    log('Finished %s. Results: front_results.csv, summary.csv' % time.strftime('%Y-%m-%d %H:%M'))


if __name__ == '__main__':
    main()
