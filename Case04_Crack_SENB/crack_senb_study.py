# -*- coding: utf-8 -*-
"""
Case 04 - Crack in a 3-point bend specimen (SENB, ASTM E399): J-integral and K_I in Abaqus vs the handbook formula.

WHAT THE SCRIPT DOES (run with:  abaqus python crack_senb_study.py   - no Abaqus/CAE needed)
  1. Builds a half model of the specimen (the crack lies on the symmetry line) as a structured mesh of
     8-node plane-strain elements (CPE8, full integration; one CPE8R run for comparison), refined towards the crack tip, and writes the Abaqus input file itself.
  2. Runs Abaqus/Standard for each case: a mesh study at a/W = 0.5, then crack lengths a/W = 0.1 ... 0.7.
  3. Reads the J-integral (10 contours) and Abaqus' own K_I from the result file, converts J to K_I
     (plane strain: K_I = sqrt(E*J/(1-nu^2))) and compares with the ASTM E399 / Srawley (1976) formula:
        K_I = P*S/(B*W^1.5) * f(a/W),
        f(x) = 3*sqrt(x)*[1.99 - x(1-x)(2.15 - 3.93x + 2.7x^2)] / [2(1+2x)(1-x)^1.5]     (S/W = 4, +-0.5 %)
  4. Writes results_crack/crack_results.csv, results_crack/contours.csv and results_crack/summary.txt.

UNITS: mm, N, MPa.  K in MPa*sqrt(mm) (divide by sqrt(1000) = 31.62 for MPa*sqrt(m)).
Works with Python 2 and Python 3 versions of Abaqus.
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
W = 50.0           # specimen width (height of the beam), mm
B = 25.0           # thickness, mm
S = 4.0 * W        # support span, mm (S/W = 4, as in ASTM E399)
OVERHANG = 0.25 * W  # beam length beyond each support
P = 10000.0        # total load, N
E_MOD = 210000.0   # MPa
NU = 0.3
H_MAX = 2.0        # largest element size, mm
GROWTH = 1.15      # element size ratio from one element to the next, away from the tip
N_CONTOURS = 10
ELEMENT = 'CPE8'   # full integration (main study); one extra run with CPE8R for comparison
MESH_STUDY = [(0.5, 0.50), (0.5, 0.20), (0.5, 0.10), (0.5, 0.05), (0.5, 0.025)]   # (a/W, tip element size mm)
TIP_H = 0.05                                                                     # tip element size for the a/W study
AW_STUDY = [0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7]
WORK_DIR = 'results_crack'
NUM_CPUS = 1
ABQ = os.environ.get('ABQ_CMD', 'abaqus')    # set by the .bat file
# =====================================================================


def f_srawley(x):
    return 3.0 * math.sqrt(x) * (1.99 - x * (1 - x) * (2.15 - 3.93 * x + 2.7 * x * x)) / \
        (2.0 * (1 + 2 * x) * (1 - x) ** 1.5)


def k_handbook(a):
    return P * S / (B * W ** 1.5) * f_srawley(a / W)


def log(msg):
    print(msg)
    with open('run_log.txt', 'a') as f:
        f.write(msg + '\n')


# ---------------------------------------------------------------------
# Mesh: graded 1D point lists
# ---------------------------------------------------------------------
def graded(length, h0, hmax, growth):
    """Element sizes: h0 at the start (crack side), growing by 'growth' up to hmax, then constant hmax.
    The left-over length is put next to the graded part, so the elements at the far edge
    (where loads and supports sit) always have exactly the size hmax, for every crack length."""
    g, total, h = [], 0.0, h0
    while h < hmax and total + h < length - 1e-9:
        g.append(h)
        total += h
        h = h * growth
    n_uni = int((length - total) // hmax + 1e-9)
    rest = length - total - n_uni * hmax
    uni = [hmax] * n_uni
    if rest > 1e-9:
        if rest < 0.5 * hmax and uni:
            uni[0] += rest
        else:
            uni.insert(0, rest)
    sizes = g + uni
    pts = [0.0]
    for sz in sizes:
        pts.append(pts[-1] + sz)
    pts[-1] = length
    return pts


def grid_lines(a, h_tip):
    half_len = S / 2.0 + OVERHANG
    # x: fine at x = 0 (crack plane), must hit the support at x = S/2 exactly
    xs = graded(S / 2.0, h_tip, H_MAX, GROWTH)
    xs += [S / 2.0 + v for v in graded(OVERHANG, H_MAX, H_MAX, GROWTH)[1:]]
    # y: fine at y = a (crack tip), from both sides
    below = [a - v for v in graded(a, h_tip, H_MAX, GROWTH)][::-1]       # 0 ... a
    above = [a + v for v in graded(W - a, h_tip, H_MAX, GROWTH)]          # a ... W
    ys = below + above[1:]
    ys[0], ys[-1] = 0.0, W
    return xs, ys, half_len


def write_input(name, a, h_tip, etype=None):
    etype = etype or ELEMENT
    xs, ys, _ = grid_lines(a, h_tip)
    # quadratic grid: add mid-side points
    X = []
    for i in range(len(xs) - 1):
        X += [xs[i], 0.5 * (xs[i] + xs[i + 1])]
    X.append(xs[-1])
    Y = []
    for j in range(len(ys) - 1):
        Y += [ys[j], 0.5 * (ys[j] + ys[j + 1])]
    Y.append(ys[-1])
    ni, nj = len(X), len(Y)
    nid = {}
    lines_n = []
    k = 0
    for j in range(nj):
        for i in range(ni):
            if i % 2 == 1 and j % 2 == 1:
                continue                         # 8-node elements have no centre node
            k += 1
            nid[(i, j)] = k
            lines_n.append('%d, %.6f, %.6f' % (k, X[i], Y[j]))
    lines_e = []
    e = 0
    for j in range(0, nj - 1, 2):
        for i in range(0, ni - 1, 2):
            e += 1
            c = [nid[(i, j)], nid[(i + 2, j)], nid[(i + 2, j + 2)], nid[(i, j + 2)],
                 nid[(i + 1, j)], nid[(i + 2, j + 1)], nid[(i + 1, j + 2)], nid[(i, j + 1)]]
            lines_e.append('%d, ' % e + ', '.join(str(v) for v in c))
    j_tip = [jj for jj in range(nj) if abs(Y[jj] - a) < 1e-9][0]
    i_sup = [ii for ii in range(ni) if abs(X[ii] - S / 2.0) < 1e-9][0]
    tip = nid[(0, j_tip)]
    lig = [nid[(0, jj)] for jj in range(j_tip, nj)]                  # x = 0, y >= a: symmetry plane
    sup = nid[(i_sup, 0)]
    load = nid[(0, nj - 1)]

    def nset(nm, ids):
        out = ['*Nset, nset=%s' % nm]
        for q in range(0, len(ids), 12):
            out.append(', '.join(str(v) for v in ids[q:q + 12]))
        return out

    txt = ['*Heading', 'SENB half model, a/W = %.3f, tip element %.4f mm (Case 04)' % (a / W, h_tip),
           '*Node'] + lines_n + ['*Element, type=%s, elset=ALL' % etype] + lines_e
    txt += nset('TIP', [tip]) + nset('LIG', lig) + nset('SUP', [sup]) + nset('LOADPT', [load])
    txt += ['*Material, name=STEEL', '*Elastic', '%g, %g' % (E_MOD, NU),
            '*Solid Section, elset=ALL, material=STEEL', '%g,' % B,
            '*Step, name=Step-1, nlgeom=NO', '*Static', '1., 1., 1e-05, 1.',
            '*Boundary', 'LIG, 1, 1', 'SUP, 2, 2',
            '*Cload', 'LOADPT, 2, %g' % (-P / 2.0),
            '*Output, field, variable=PRESELECT',
            '*Output, history, frequency=1',
            '*Contour Integral, crack name=CRJ, contours=%d, symm, type=J' % N_CONTOURS,
            'TIP, 0., 1., 0.',
            '*Contour Integral, crack name=CRK, contours=%d, symm, type=K FACTORS' % N_CONTOURS,
            'TIP, 0., 1., 0.',
            '*End Step']
    with open(name + '.inp', 'w') as f:
        f.write('\n'.join(txt) + '\n')
    return e, len(lines_n)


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


def read_contours(name):
    """J per contour and K1 per contour from the history output of the .odb."""
    from odbAccess import openOdb
    odb = openOdb(name + '.odb', readOnly=True)
    j, k1, other = {}, {}, []
    try:
        st = odb.steps['Step-1']
        for rk in st.historyRegions.keys():
            hr = st.historyRegions[rk]
            for key in hr.historyOutputs.keys():
                mt = re.search(r'Contour_(\d+)', key)
                if not mt:
                    continue
                c = int(mt.group(1))
                val = hr.historyOutputs[key].data[-1][1]
                if key.startswith('J at'):
                    j[c] = val
                elif key.startswith('K1 at'):
                    k1[c] = val
                else:
                    other.append(key)
        if not j:
            log('    history output names found: ' + '; '.join(sorted(set(other))[:12]))
    finally:
        odb.close()
    return j, k1


def main():
    if not os.path.exists(WORK_DIR):
        os.makedirs(WORK_DIR)
    os.chdir(WORK_DIR)
    if os.path.exists('run_log.txt'):
        os.remove('run_log.txt')
    log('Case 04 - SENB crack: J-integral and K_I vs ASTM E399 / Srawley (1976)   (script version 1)')
    log('W = %g mm, B = %g mm, S = %g mm, P = %g N, E = %g MPa, nu = %g, plane strain, %s' % (W, B, S, P, E_MOD, NU, ELEMENT))
    cases = [('mesh', aw, h, ELEMENT) for aw, h in MESH_STUDY] + [('aw', aw, TIP_H, ELEMENT) for aw in AW_STUDY] \
        + [('elem', 0.5, TIP_H, 'CPE8R')]
    rows, crows = [], []
    for kind, aw, h, et in cases:
        a = aw * W
        name = 'SENB_aw%03d_h%04d%s' % (int(round(aw * 100)), int(round(h * 1000)), '' if et == ELEMENT else '_' + et)
        if kind == 'aw' and (aw, h) in MESH_STUDY:
            continue                                     # already run in the mesh study
        n_el, n_nd = write_input(name, a, h, et)
        log('%s: a/W = %.2f, tip element %.3f mm, %d %s elements' % (name, aw, h, n_el, et))
        ok, wall = run(name)
        row = {'study': kind, 'job': name, 'a_over_W': '%.2f' % aw, 'tip_element_mm': h, 'elements': n_el, 'element_type': et,
               'K_handbook': '%.2f' % k_handbook(a), 'wall_time_s': '%.0f' % wall}
        if not ok:
            row['status'] = 'FAILED'
            log('    job failed - see %s.dat / .msg' % name)
            rows.append(row)
            continue
        try:
            j, k1 = read_contours(name)
        except Exception as exc:
            j, k1 = {}, {}
            log('    could not read contours: %s' % exc)
        if not j:
            row['status'] = 'NO J OUTPUT'
            rows.append(row)
            log('    no J-integral found in the result file')
            continue
        cs = sorted(j)
        outer = [c for c in cs if c >= 3]                # the first two rings are less accurate
        j_mean = sum(j[c] for c in outer) / len(outer)
        spread = 100.0 * (max(j[c] for c in outer) - min(j[c] for c in outer)) / j_mean
        k_j = math.sqrt(E_MOD * j_mean / (1 - NU ** 2))
        k_ab = (sum(k1[c] for c in outer if c in k1) / len([c for c in outer if c in k1])) if k1 else float('nan')
        kh = k_handbook(a)
        row.update({'J_mean_N_per_mm': '%.6g' % j_mean, 'J_spread_pct': '%.3f' % spread,
                    'K_from_J': '%.2f' % k_j, 'K_from_J_err_pct': '%.3f' % (100 * (k_j - kh) / kh),
                    'K1_abaqus': '%.2f' % k_ab, 'K1_abaqus_err_pct': '%.3f' % (100 * (k_ab - kh) / kh),
                    'status': 'OK'})
        for c in cs:
            crows.append({'job': name, 'contour': c, 'J': '%.6g' % j[c], 'K1': '%.4f' % k1.get(c, float('nan')),
                          'K_from_J': '%.4f' % math.sqrt(E_MOD * j[c] / (1 - NU ** 2))})
        log('    K_I from J = %.2f, Abaqus K1 = %.2f, handbook = %.2f MPa*sqrt(mm)  ->  %+.3f %% / %+.3f %%, '
            'J spread over contours 3-%d: %.3f %%' % (k_j, k_ab, kh, 100 * (k_j - kh) / kh, 100 * (k_ab - kh) / kh,
                                                     N_CONTOURS, spread))
        rows.append(row)
        cols = ['study', 'job', 'a_over_W', 'tip_element_mm', 'elements', 'element_type', 'J_mean_N_per_mm', 'J_spread_pct',
                'K_from_J', 'K1_abaqus', 'K_handbook', 'K_from_J_err_pct', 'K1_abaqus_err_pct', 'wall_time_s', 'status']
        with open('crack_results.csv', 'w') as f:
            f.write(','.join(cols) + '\n')
            for r in rows:
                f.write(','.join(str(r.get(c, '')) for c in cols) + '\n')
        with open('contours.csv', 'w') as f:
            f.write('job,contour,J_N_per_mm,K1_abaqus,K_from_J\n')
            for r in crows:
                f.write('%s,%s,%s,%s,%s\n' % (r['job'], r['contour'], r['J'], r['K1'], r['K_from_J']))
    with open('summary.txt', 'w') as f:
        f.write('SENB crack, ASTM E399 geometry (S/W = 4), plane strain. K in MPa*sqrt(mm).\n\n')
        for r in rows:
            f.write('%-5s %-5s a/W %s  tip %-6s %6s el.  K_from_J %8s  K1 %8s  handbook %8s  err %s %% / %s %%  %s\n'
                    % (r['study'], r['element_type'], r['a_over_W'], r['tip_element_mm'], r['elements'], r.get('K_from_J', ''),
                       r.get('K1_abaqus', ''), r['K_handbook'], r.get('K_from_J_err_pct', ''),
                       r.get('K1_abaqus_err_pct', ''), r.get('status', '')))
    log(open('summary.txt').read())
    log('Done. Results in %s' % os.getcwd())


if __name__ == '__main__':
    main()
