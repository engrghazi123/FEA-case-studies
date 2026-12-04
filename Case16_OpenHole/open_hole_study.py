# -*- coding: utf-8 -*-
"""
Case 16 - STRESS AROUND A HOLE IN A COMPOSITE LAMINATE: Abaqus compared with the Lekhnitskii solution for an
infinite orthotropic plate with a circular hole under tension.

WHAT THE SCRIPT DOES (run with:  abaqus python open_hole_study.py   - no Abaqus/CAE needed)
  1. Ply data: carbon/epoxy T300/5208 (Tsai & Hahn 1980): E1 = 181 GPa, E2 = 10.3 GPa, nu12 = 0.28, G12 = 7.17 GPa,
     ply thickness 0.125 mm, 8 plies (t = 1 mm).
  2. Laminate stiffness from classical laminate theory (A matrix) -> in-plane engineering constants Ex, Ey, nu_xy, G_xy.
  3. Lekhnitskii (infinite orthotropic plate, circular hole, tension sigma along x), hoop stress at the hole edge:
        sigma_theta / sigma = (E_theta / Ex) [ -k cos^2(theta) + (1 + n) sin^2(theta) ]
        k = sqrt(Ex / Ey),   n = sqrt( 2 (k - nu_xy) + Ex / G_xy )
        1 / E_theta = sin^4(theta) / Ex + (1 / G_xy - 2 nu_xy / Ex) sin^2(theta) cos^2(theta) + cos^4(theta) / Ey
     theta is measured from the load direction. Kt = the largest value along the hole edge: at theta = 90 deg it is
     1 + n, but for some laminates (for example +-45) the largest value is at another angle.
  4. Writes the Abaqus input files of a QUARTER plate (two symmetry planes through the hole centre), mesh made by the
     script: 8-node quadrilaterals, very small elements at the hole edge.
       - "2D" model: plane stress CPS8R with the laminate's engineering constants (a homogeneous orthotropic plate,
         exactly the plate of the Lekhnitskii solution);
       - "SH" model: shell S8R with the real ply stack (*Shell Section, composite), as a check that the homogeneous
         plate gives the same laminate stress.
  5. Runs Abaqus, reads the stress at every node of the hole edge (average of the elements around the node), turns it
     into the hoop stress and compares it with Lekhnitskii.
  6. Writes results_openhole/openhole_results.csv (one line per run) and <job>_hole.csv (hoop stress along the hole).

UNITS: mm, N, MPa.
"""
from __future__ import print_function
import os
import math
import subprocess
import time

# =====================================================================
# SETTINGS
# =====================================================================
PLY = dict(E1=181000.0, E2=10300.0, NU12=0.28, G12=7170.0, T=0.125)   # T300/5208, Tsai & Hahn (1980)
STEEL = dict(E=210000.0, NU=0.3)                                     # isotropic check (Kirsch: Kt = 3)
D_HOLE = 6.0          # hole diameter, mm
W_OVER_D = 20.0       # plate width / hole diameter
L_OVER_W = 2.0        # plate length / plate width
SIGMA = 100.0         # applied stress (laminate average), MPa
LAMINATES = {         # ply angles from the outside to the middle plane (symmetric: the list is mirrored)
    'ISO': None,                              # steel plate, same thickness
    'UD0': [0, 0, 0, 0],                      # [0]8   load along the fibres
    'UD90': [90, 90, 90, 90],                 # [90]8  load across the fibres
    'CP': [0, 90, 0, 90],                     # [0/90]2s  cross-ply
    'QI': [0, 45, -45, 90],                   # [0/45/-45/90]s  quasi-isotropic
    'AP': [45, -45, 45, -45],                 # [45/-45]2s  angle-ply
}
MESH = {'c': dict(nt=24, nr=18, nx=10), 'n': dict(nt=48, nr=36, nx=16), 'f': dict(nt=96, nr=72, nx=24)}
# runs: (laminate, model, mesh, W/D)
RUNS = [('ISO', '2D', 'n', W_OVER_D), ('UD0', '2D', 'n', W_OVER_D), ('UD90', '2D', 'n', W_OVER_D),
        ('CP', '2D', 'n', W_OVER_D), ('QI', '2D', 'n', W_OVER_D), ('AP', '2D', 'n', W_OVER_D),
        ('CP', 'SH', 'n', W_OVER_D), ('QI', 'SH', 'n', W_OVER_D), ('AP', 'SH', 'n', W_OVER_D),
        ('UD0', '2D', 'c', W_OVER_D), ('UD0', '2D', 'f', W_OVER_D),        # mesh check, highest Kt
        ('QI', '2D', 'c', W_OVER_D), ('QI', '2D', 'f', W_OVER_D),          # mesh check, Kt about 3
        ('UD0', '2D', 'n', 2 * W_OVER_D)]                                  # width check: twice as wide
WORK_DIR = os.environ.get('OH_WORK', 'results_openhole')
NUM_CPUS = int(os.environ.get('OH_CPUS', '4'))
ONLY = os.environ.get('OH_ONLY', '').strip()
ABQ = os.environ.get('ABQ_CMD', 'abaqus')
# =====================================================================
R = 0.5 * D_HOLE


def log(msg):
    print(msg)
    with open('run_log.txt', 'a') as f:
        f.write(msg + '\n')


def job_name(lam, model, mesh, wd):
    return 'OH_%s_%s_%s%s' % (lam, model, mesh, '' if wd == W_OVER_D else '_W%d' % int(round(wd)))


# ---------------------------------------------------------------- laminate theory and Lekhnitskii
def ply_stack(lam):
    half = LAMINATES[lam]
    return half + half[::-1]


def inv3(m):
    a, b, c = m[0]
    d, e, f = m[1]
    g, h, i = m[2]
    det = a * (e * i - f * h) - b * (d * i - f * g) + c * (d * h - e * g)
    return [[(e * i - f * h) / det, (c * h - b * i) / det, (b * f - c * e) / det],
            [(f * g - d * i) / det, (a * i - c * g) / det, (c * d - a * f) / det],
            [(d * h - e * g) / det, (b * g - a * h) / det, (a * e - b * d) / det]]


def laminate_constants(lam):
    """In-plane engineering constants (Ex, Ey, nu_xy, Gxy) and thickness of a laminate, from the A matrix.
    For ISO: the steel values."""
    if lam == 'ISO':
        E, nu = STEEL['E'], STEEL['NU']
        return dict(Ex=E, Ey=E, nuxy=nu, Gxy=E / (2 * (1 + nu)), t=8 * PLY['T'], A16=0.0)
    E1, E2, n12, G12, tp = PLY['E1'], PLY['E2'], PLY['NU12'], PLY['G12'], PLY['T']
    n21 = n12 * E2 / E1
    q11, q22, q12, q66 = E1 / (1 - n12 * n21), E2 / (1 - n12 * n21), n12 * E2 / (1 - n12 * n21), G12
    A = [[0.0] * 3 for _ in range(3)]
    stack = ply_stack(lam)
    for ang in stack:
        c, s = math.cos(math.radians(ang)), math.sin(math.radians(ang))
        Q11 = q11 * c ** 4 + 2 * (q12 + 2 * q66) * s * s * c * c + q22 * s ** 4
        Q22 = q11 * s ** 4 + 2 * (q12 + 2 * q66) * s * s * c * c + q22 * c ** 4
        Q12 = (q11 + q22 - 4 * q66) * s * s * c * c + q12 * (s ** 4 + c ** 4)
        Q66 = (q11 + q22 - 2 * q12 - 2 * q66) * s * s * c * c + q66 * (s ** 4 + c ** 4)
        Q16 = (q11 - q12 - 2 * q66) * s * c ** 3 + (q12 - q22 + 2 * q66) * s ** 3 * c
        Q26 = (q11 - q12 - 2 * q66) * s ** 3 * c + (q12 - q22 + 2 * q66) * s * c ** 3
        Qb = [[Q11, Q12, Q16], [Q12, Q22, Q26], [Q16, Q26, Q66]]
        for i in range(3):
            for j in range(3):
                A[i][j] += Qb[i][j] * tp
    t = tp * len(stack)
    a = inv3(A)
    return dict(Ex=1.0 / (t * a[0][0]), Ey=1.0 / (t * a[1][1]), nuxy=-a[0][1] / a[0][0], Gxy=1.0 / (t * a[2][2]),
                t=t, A16=A[0][2])


def lekhnitskii_max(c):
    """Largest hoop stress / applied stress along the hole edge (0.1 deg steps) and its angle."""
    return max((lekhnitskii(c, 0.1 * i), 0.1 * i) for i in range(901))


def lekhnitskii(c, theta_deg):
    """Hoop stress / applied stress at the edge of a circular hole in an infinite orthotropic plate, tension along x."""
    Ex, Ey, nu, G = c['Ex'], c['Ey'], c['nuxy'], c['Gxy']
    k = math.sqrt(Ex / Ey)
    n = math.sqrt(2 * (k - nu) + Ex / G)
    th = math.radians(theta_deg)
    s2, c2 = math.sin(th) ** 2, math.cos(th) ** 2
    e_th = 1.0 / (s2 * s2 / Ex + (1.0 / G - 2 * nu / Ex) * s2 * c2 + c2 * c2 / Ey)
    return e_th / Ex * (-k * c2 + (1 + n) * s2)


# ---------------------------------------------------------------- mesh
def graded(n, h0, total):
    """n element lengths, the first h0, growing geometrically, sum = total."""
    if h0 * n >= total:
        return [total / n] * n
    lo, hi = 1.0 + 1e-9, 2.0
    while h0 * (hi ** n - 1) / (hi - 1) < total:
        hi *= 2
    for _ in range(200):
        r = 0.5 * (lo + hi)
        if h0 * (r ** n - 1) / (r - 1) < total:
            lo = r
        else:
            hi = r
    return [h0 * r ** i for i in range(n)]


def boundaries(lengths):
    b = [0.0]
    for h in lengths:
        b.append(b[-1] + h)
    return b


def half_steps(b):
    """element boundaries -> node positions with the mid-side nodes in the middle of each element."""
    out = []
    for i in range(len(b) - 1):
        out += [b[i], 0.5 * (b[i] + b[i + 1])]
    return out + [b[-1]]


def build_mesh(mesh, wd):
    """Quarter plate x in [0, L/2], y in [0, W/2] with a quarter hole of radius R at the origin.
    Block A: from the hole to the square x, y <= W/2 (rays from the hole edge to the square edge).
    Block B: rectangle x in [W/2, L/2], y in [0, W/2]."""
    nt, nr, nx = MESH[mesh]['nt'], MESH[mesh]['nr'], MESH[mesh]['nx']
    b = 0.5 * wd * D_HOLE
    xe = 0.5 * L_OVER_W * wd * D_HOLE
    nodes, nid = {}, {}

    def add(key, x, y):
        nid[key] = len(nodes) + 1
        nodes[nid[key]] = (x, y)

    h_arc = 0.5 * math.pi * R / nt
    s_b = boundaries(graded(nr, 0.5 * h_arc, b - R))
    s_b = [v / s_b[-1] for v in s_b]
    s_n = half_steps(s_b)                                   # 2 nr + 1 values from 0 to 1
    for p in range(2 * nt + 1):
        th = 0.5 * math.pi * p / (2 * nt)
        hx, hy = R * math.cos(th), R * math.sin(th)
        u = 2.0 * p / (2 * nt)
        ox, oy = (b, u * b) if u <= 1.0 else (b * (2.0 - u), b)
        for k, s in enumerate(s_n):
            add(('A', p, k), hx + s * (ox - hx), hy + s * (oy - hy))
    # block B: its first column is the right edge of block A (p = 0..nt, k = 2 nr)
    h1 = (b - R) * (s_b[-1] - s_b[-2])
    x_b = [b + v for v in boundaries(graded(nx, h1, xe - b))]
    x_n = half_steps(x_b)
    for m, x in enumerate(x_n):
        for q in range(nt + 1):
            if m == 0:
                nid[('B', 0, q)] = nid[('A', q, 2 * nr)]
            else:
                add(('B', m, q), x, b * q / nt)
    elems = []
    for i in range(nt):
        for j in range(nr):
            P, K = 2 * i, 2 * j
            c = [nid[('A', P, K)], nid[('A', P, K + 2)], nid[('A', P + 2, K + 2)], nid[('A', P + 2, K)],
                 nid[('A', P, K + 1)], nid[('A', P + 1, K + 2)], nid[('A', P + 2, K + 1)], nid[('A', P + 1, K)]]
            elems.append(c)
    edge_el = []
    for m in range(nx):
        for q in range(nt // 2):
            M, Q = 2 * m, 2 * q
            c = [nid[('B', M, Q)], nid[('B', M + 2, Q)], nid[('B', M + 2, Q + 2)], nid[('B', M, Q + 2)],
                 nid[('B', M + 1, Q)], nid[('B', M + 2, Q + 1)], nid[('B', M + 1, Q + 2)], nid[('B', M, Q + 1)]]
            elems.append(c)
            if m == nx - 1:
                edge_el.append(c)
    hole = [(90.0 * p / (2 * nt), nid[('A', p, 0)]) for p in range(2 * nt + 1)]
    xsym = sorted(set([nid[('A', 2 * nt, k)] for k in range(2 * nr + 1)]))
    ysym = sorted(set([nid[('A', 0, k)] for k in range(2 * nr + 1)] + [nid[('B', m, 0)] for m in range(len(x_n))]))
    far = nid[('B', len(x_n) - 1, nt)]
    return nodes, elems, edge_el, hole, xsym, ysym, far, b


def check_elements(nodes, elems):
    """Jacobian of every 8-node element at the 3 x 3 Gauss points (must be > 0): the same test Abaqus does."""
    g = [-math.sqrt(0.6), 0.0, math.sqrt(0.6)]
    xi_n = [(-1, -1), (1, -1), (1, 1), (-1, 1), (0, -1), (1, 0), (0, 1), (-1, 0)]
    bad = 0
    for e in elems:
        xy = [nodes[n] for n in e]
        for xi in g:
            for et in g:
                dxdxi = dxdet = dydxi = dydet = 0.0
                for a, (xa, ea) in enumerate(xi_n):
                    if a < 4:
                        dN_dxi = 0.25 * xa * (1 + et * ea) * (2 * xi * xa + et * ea)
                        dN_det = 0.25 * ea * (1 + xi * xa) * (xi * xa + 2 * et * ea)
                    elif xa == 0:
                        dN_dxi = -xi * (1 + et * ea)
                        dN_det = 0.5 * ea * (1 - xi * xi)
                    else:
                        dN_dxi = 0.5 * xa * (1 - et * et)
                        dN_det = -et * (1 + xi * xa)
                    dxdxi += dN_dxi * xy[a][0]
                    dxdet += dN_det * xy[a][0]
                    dydxi += dN_dxi * xy[a][1]
                    dydet += dN_det * xy[a][1]
                if dxdxi * dydet - dxdet * dydxi <= 0:
                    bad += 1
    return bad


def write_input(name, lam, model, mesh, wd):
    nodes, elems, edge_el, hole, xsym, ysym, far, b = build_mesh(mesh, wd)
    c = laminate_constants(lam)
    t = c['t']
    L_ = ['*Heading', name + ' - open hole, ' + lam + ', ' + model, '*Node']
    L_ += ['%d, %.6f, %.6f, 0.0' % (n, x, y) for n, (x, y) in sorted(nodes.items())]
    et = 'CPS8R' if model == '2D' else 'S8R'
    L_ += ['*Element, type=%s, elset=ALL' % et]
    L_ += ['%d, %s' % (i + 1, ', '.join(str(v) for v in e)) for i, e in enumerate(elems)]

    def nset(nm, ids):
        out = ['*Nset, nset=%s' % nm]
        for i in range(0, len(ids), 16):
            out.append(', '.join(str(v) for v in ids[i:i + 16]))
        return out
    L_ += nset('XSYM', xsym) + nset('YSYM', ysym) + nset('HOLE', [h for _, h in hole]) + nset('FAR', [far])
    if model == '2D':
        # material directions = global x (1) and y (2); Abaqus needs an explicit orientation for LAMINA in 2D elements
        L_ += ['*Orientation, name=ORI, system=RECTANGULAR', '1., 0., 0., 0., 1., 0.', '3, 0.',
               '*Solid Section, elset=ALL, material=MAT, orientation=ORI', '%g' % t, '*Material, name=MAT']
        if lam == 'ISO':
            L_ += ['*Elastic', '%g, %g' % (STEEL['E'], STEEL['NU'])]
        else:
            L_ += ['*Elastic, type=LAMINA',
                   '%.3f, %.3f, %.5f, %.3f, %.3f, %.3f' % (c['Ex'], c['Ey'], c['nuxy'], c['Gxy'], c['Gxy'], c['Gxy'])]
        bc = ['XSYM, 1, 1', 'YSYM, 2, 2']
    else:
        L_ += ['*Shell Section, elset=ALL, composite']
        L_ += ['%g, 3, PLY, %g' % (PLY['T'], a) for a in ply_stack(lam)]
        L_ += ['*Material, name=PLY', '*Elastic, type=LAMINA',
               '%g, %g, %g, %g, %g, %g' % (PLY['E1'], PLY['E2'], PLY['NU12'], PLY['G12'], PLY['G12'], 3500.0)]
        L_ += nset('ALLN', sorted(nodes.keys()))
        bc = ['XSYM, XSYMM', 'YSYM, YSYMM', 'ALLN, 3, 5']        # in-plane load only: no bending
    # tension SIGMA on the edge x = L/2 as consistent nodal forces (quadratic edge: 1/6, 4/6, 1/6)
    f = {}
    for e in edge_el:
        n2, n3, n6 = e[1], e[2], e[5]
        h = abs(nodes[n3][1] - nodes[n2][1])
        F = SIGMA * t * h
        for n, w in ((n2, 1.0 / 6), (n3, 1.0 / 6), (n6, 4.0 / 6)):
            f[n] = f.get(n, 0.0) + w * F
    L_ += ['*Step, name=Tension', '*Static', '*Boundary'] + bc + ['*Cload']
    L_ += ['%d, 1, %.8g' % (n, v) for n, v in sorted(f.items())]
    L_ += ['*Output, field', '*Node Output', 'U,', '*Element Output, position=NODES']
    L_ += ['S,'] if model == '2D' else ['SF,']
    L_ += ['*End Step']
    with open(name + '.inp', 'w') as fo:
        fo.write('\n'.join(L_) + '\n')
    return dict(n_el=len(elems), n_nd=len(nodes), hole=hole, far=far, t=t, b=b,
                bad=check_elements(nodes, elems), F_total=sum(f.values()))


# ---------------------------------------------------------------- run and read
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


def read_hole(name, model, info):
    """Hoop stress at the hole nodes and the far-field stress, averaged over the elements around each node.
    Two ways, as a check of each other:
      (a) Abaqus turns the stress into a cylindrical system around the hole centre (component 2 = hoop);
      (b) my own transformation of the x-y components: s_theta = sx sin^2 + sy cos^2 - 2 sxy sin cos.
    2D model: stress S. Shell model: section force SF / laminate thickness (laminate average stress)."""
    from odbAccess import openOdb
    from abaqusConstants import ELEMENT_NODAL, CYLINDRICAL
    odb = openOdb(name + '.odb', readOnly=True)
    try:
        fr = odb.steps['Tension'].frames[-1]
        key = 'S' if model == '2D' else 'SF'
        fo = fr.fieldOutputs[key]
        labels = list(fo.componentLabels)
        i11, i22 = labels.index(key + '11' if model == '2D' else 'SF1'), labels.index(key + '22' if model == '2D' else 'SF2')
        i12 = labels.index('S12' if model == '2D' else 'SF3')
        scale = 1.0 if model == '2D' else 1.0 / info['t']
        want = set([n for _, n in info['hole']] + [info['far']])

        def nodal(field):
            acc = {}
            for v in field.getSubset(position=ELEMENT_NODAL).values:
                if v.nodeLabel in want:
                    a = acc.setdefault(v.nodeLabel, [0.0, 0.0, 0.0, 0])
                    a[0] += v.data[i11] * scale
                    a[1] += v.data[i22] * scale
                    a[2] += v.data[i12] * scale
                    a[3] += 1
            return dict((n, (a[0] / a[3], a[1] / a[3], a[2] / a[3])) for n, a in acc.items())
        xy = nodal(fo)
        try:
            cs = odb.rootAssembly.DatumCsysByThreePoints(name='CYL', coordSysType=CYLINDRICAL, origin=(0., 0., 0.),
                                                         point1=(1., 0., 0.), point2=(0., 1., 0.))
            cyl = nodal(fo.getTransformedField(datumCsys=cs))
        except Exception as e:
            log('    (cylindrical transformation not available: %s)' % e)
            cyl = None
    finally:
        odb.close()
    out, diff = [], 0.0
    for th, n in info['hole']:
        sx, sy, sxy = xy[n]
        r = math.radians(th)
        own = sx * math.sin(r) ** 2 + sy * math.cos(r) ** 2 - 2 * sxy * math.sin(r) * math.cos(r)
        if cyl is not None:
            hoop = cyl[n][1]
            diff = max(diff, abs(hoop - own))
        else:
            hoop = own
        out.append((th, hoop))
    n45 = [n for th, n in info['hole'] if abs(th - 45.0) < 1e-6]
    if n45:
        log('    %s components %s; at 45 deg (x-y): %.2f, %.2f, %.2f MPa; own vs Abaqus hoop transformation: largest '
            'difference %.3f MPa' % (key, ','.join(labels), xy[n45[0]][0], xy[n45[0]][1], xy[n45[0]][2], diff))
    return out, xy[info['far']][0]


def main():
    if not os.path.isdir(WORK_DIR):
        os.makedirs(WORK_DIR)
    os.chdir(WORK_DIR)
    log('=' * 100)
    log('Case 16 open hole study started %s, %d cores' % (time.strftime('%Y-%m-%d %H:%M'), NUM_CPUS))
    for lam in sorted(LAMINATES):
        c = laminate_constants(lam)
        log('%-5s Ex %8.0f  Ey %8.0f  nu_xy %.4f  Gxy %7.0f MPa  t %.2f mm  A16 %.1e  Lekhnitskii Kt = %.3f'
            % (lam, c['Ex'], c['Ey'], c['nuxy'], c['Gxy'], c['t'], c['A16'], lekhnitskii_max(c)[0]))
    rows = []
    for lam, model, mesh, wd in RUNS:
        job = job_name(lam, model, mesh, wd)
        if ONLY and job != ONLY:
            continue
        info = write_input(job, lam, model, mesh, wd)
        c = laminate_constants(lam)
        kt_l, th_l = lekhnitskii_max(c)
        log('%s: %d elements, %d nodes, W/D %g, %d bad integration points; total force %.1f N (expected %.1f)'
            % (job, info['n_el'], info['n_nd'], wd, info['bad'], info['F_total'], SIGMA * c['t'] * info['b']))
        if info['bad']:
            log('    mesh has bad elements - not run')
            rows.append('%s,%s,%s,%s,%g,%d,,,,,,,,,MESH' % (job, lam, model, mesh, wd, info['n_el']))
            continue
        ok, wall = run(job)
        if not ok:
            log('    job failed - see %s.dat / .msg' % job)
            rows.append('%s,%s,%s,%s,%g,%d,,,%.4f,%.1f,,,,%.0f,FAILED' % (job, lam, model, mesh, wd, info['n_el'], kt_l,
                                                                            th_l, wall))
            continue
        hole, s_far = read_hole(job, model, info)
        th_max, s_max = max(hole, key=lambda q: q[1])
        kt = s_max / SIGMA
        dev = max(abs(s / SIGMA - lekhnitskii(c, th)) for th, s in hole) / kt_l * 100.0
        with open(job + '_hole.csv', 'w') as f:
            f.write('theta_deg,sigma_theta_over_sigma_FE,sigma_theta_over_sigma_Lekhnitskii\n')
            for th, s in hole:
                f.write('%.3f,%.5f,%.5f\n' % (th, s / SIGMA, lekhnitskii(c, th)))
        rows.append('%s,%s,%s,%s,%g,%d,%.4f,%.1f,%.4f,%.1f,%.2f,%.2f,%.2f,%.0f,OK'
                    % (job, lam, model, mesh, wd, info['n_el'], kt, th_max, kt_l, th_l, 100.0 * (kt / kt_l - 1.0), dev,
                       s_far, wall))
        log('    done in %.0f s: Kt FE %.3f at %.1f deg, Lekhnitskii %.3f at %.1f deg (%+.2f %%); largest difference '
            'along the hole %.2f %% of Kt; far-field stress %.2f MPa'
            % (wall, kt, th_max, kt_l, th_l, 100.0 * (kt / kt_l - 1.0), dev, s_far))
    with open('openhole_results.csv', 'w') as f:
        f.write('job,laminate,model,mesh,W_over_D,elements,Kt_FE,theta_max_FE_deg,Kt_Lekhnitskii,theta_max_L_deg,'
                'Kt_diff_pct,max_diff_along_hole_pct_of_Kt,far_field_stress_MPa,wall_time_s,status\n')
        f.write('\n'.join(rows) + '\n')
    log('Finished %s. Results: openhole_results.csv' % time.strftime('%Y-%m-%d %H:%M'))


if __name__ == '__main__':
    main()
