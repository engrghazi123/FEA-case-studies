# -*- coding: utf-8 -*-
"""
Case 04 - follow-up: why is K_I about 0.7 % below the handbook (and 2.7 % at a/W = 0.1)?
Run with:  abaqus python crack_senb_followup.py   (needs crack_senb_study.py in the same folder)

Four model variants, each at a/W = 0.1 and 0.5 (tip element 0.05 mm, CPE8):
  base      - as in the main study: load and supports on single nodes, largest element 2 mm, overhang 0.25 W
  patch     - load spread over 2 mm at the top, supports on a flat 2 mm pad (no single-node points)
  fine      - largest element 1 mm and slower growth (1.10) everywhere away from the crack
  overhang  - beam ends 1.0 W beyond the supports instead of 0.25 W
Results: results_crack_followup/followup_results.csv and summary.txt
"""
from __future__ import print_function
import os
import math
import crack_senb_study as c

WORK_DIR = 'results_crack_followup'
CASES_AW = [0.1, 0.5]
TIP_H = 0.05
VARIANTS = [
    ('base',     dict()),
    ('patch',    dict(load_hw=1.0, sup_hw=1.0)),
    ('fine',     dict(hmax=1.0, growth=1.10)),
    ('overhang', dict(overhang=1.0 * c.W)),
]


def seg(length, h0, hmax, growth, reverse=False):
    """Points 0..length, sizes growing from h0 (at 0, or at 'length' if reverse) up to hmax."""
    p = c.graded(length, h0, hmax, growth)
    if reverse:
        p = [length - v for v in p[::-1]]
    return p


def join(chunks):
    pts = [0.0]
    x0 = 0.0
    for length, pts_local in chunks:
        pts += [x0 + v for v in pts_local[1:]]
        x0 += length
    return pts


def grid(a, h, hmax, growth, overhang, load_hw, sup_hw):
    half_s = c.S / 2.0
    if load_hw > 0 or sup_hw > 0:
        fine = 0.25                                   # element size on the load and support pads
        lw = max(load_hw, 0.5)
        x_ch = [(lw, seg(lw, h, fine, growth)),
                (half_s - sup_hw - lw - 3.0, seg(half_s - sup_hw - lw - 3.0, fine, hmax, growth)),
                (3.0, seg(3.0, fine, hmax, growth, reverse=True)),
                (2 * sup_hw, seg(2 * sup_hw, fine, fine, growth)),
                (overhang - sup_hw, seg(overhang - sup_hw, fine, hmax, growth))]
        xs = join(x_ch)
    else:
        xs = c.graded(half_s, h, hmax, growth)
        xs += [half_s + v for v in c.graded(overhang, hmax, hmax, growth)[1:]]
    below = [a - v for v in c.graded(a, h, hmax, growth)][::-1]
    above = [a + v for v in c.graded(c.W - a, h, hmax, growth)]
    ys = below + above[1:]
    ys[0], ys[-1] = 0.0, c.W
    return xs, ys


def write_input(name, a, h, hmax=None, growth=None, overhang=None, load_hw=0.0, sup_hw=0.0):
    hmax = hmax or c.H_MAX
    growth = growth or c.GROWTH
    overhang = overhang if overhang is not None else c.OVERHANG
    xs, ys = grid(a, h, hmax, growth, overhang, load_hw, sup_hw)
    X = []
    for i in range(len(xs) - 1):
        X += [xs[i], 0.5 * (xs[i] + xs[i + 1])]
    X.append(xs[-1])
    Y = []
    for j in range(len(ys) - 1):
        Y += [ys[j], 0.5 * (ys[j] + ys[j + 1])]
    Y.append(ys[-1])
    ni, nj = len(X), len(Y)
    nid, lines_n, k = {}, [], 0
    for j in range(nj):
        for i in range(ni):
            if i % 2 == 1 and j % 2 == 1:
                continue
            k += 1
            nid[(i, j)] = k
            lines_n.append('%d, %.6f, %.6f' % (k, X[i], Y[j]))
    lines_e, e = [], 0
    for j in range(0, nj - 1, 2):
        for i in range(0, ni - 1, 2):
            e += 1
            cn = [nid[(i, j)], nid[(i + 2, j)], nid[(i + 2, j + 2)], nid[(i, j + 2)],
                  nid[(i + 1, j)], nid[(i + 2, j + 1)], nid[(i + 1, j + 2)], nid[(i, j + 1)]]
            lines_e.append('%d, ' % e + ', '.join(str(v) for v in cn))
    j_tip = [jj for jj in range(nj) if abs(Y[jj] - a) < 1e-9][0]
    tip = nid[(0, j_tip)]
    lig = [nid[(0, jj)] for jj in range(j_tip, nj)]
    half_s = c.S / 2.0
    # supports
    if sup_hw > 0:
        sup = [nid[(i, 0)] for i in range(ni) if abs(X[i] - half_s) <= sup_hw + 1e-9 and (i, 0) in nid]
    else:
        sup = [nid[[i for i in range(ni) if abs(X[i] - half_s) < 1e-9][0], 0]]
    # loads: single node, or consistent nodal forces of a uniform line load on 3-node element edges
    cl = {}
    if load_hw > 0:
        q = (c.P / 2.0) / load_hw                       # N per mm of the half-pad width
        for i in range(0, ni - 1, 2):
            if X[i + 2] <= load_hw + 1e-9:
                L = X[i + 2] - X[i]
                for ii, w in ((i, 1.0 / 6), (i + 1, 4.0 / 6), (i + 2, 1.0 / 6)):
                    n = nid[(ii, nj - 1)]
                    cl[n] = cl.get(n, 0.0) - q * L * w
    else:
        cl[nid[(0, nj - 1)]] = -c.P / 2.0
    total = sum(cl.values())
    if abs(total + c.P / 2.0) > 1e-6 * c.P:
        raise RuntimeError('load does not add up: %g' % total)

    def nset(nm, ids):
        out = ['*Nset, nset=%s' % nm]
        for q0 in range(0, len(ids), 12):
            out.append(', '.join(str(v) for v in ids[q0:q0 + 12]))
        return out

    txt = ['*Heading', 'SENB half model follow-up %s' % name, '*Node'] + lines_n + \
        ['*Element, type=%s, elset=ALL' % c.ELEMENT] + lines_e
    txt += nset('TIP', [tip]) + nset('LIG', lig) + nset('SUP', sup)
    txt += ['*Material, name=STEEL', '*Elastic', '%g, %g' % (c.E_MOD, c.NU),
            '*Solid Section, elset=ALL, material=STEEL', '%g,' % c.B,
            '*Step, name=Step-1, nlgeom=NO', '*Static', '1., 1., 1e-05, 1.',
            '*Boundary', 'LIG, 1, 1', 'SUP, 2, 2', '*Cload']
    txt += ['%d, 2, %.8g' % (n, v) for n, v in sorted(cl.items())]
    txt += ['*Output, field, variable=PRESELECT', '*Output, history, frequency=1',
            '*Contour Integral, crack name=CRJ, contours=%d, symm, type=J' % c.N_CONTOURS, 'TIP, 0., 1., 0.',
            '*Contour Integral, crack name=CRK, contours=%d, symm, type=K FACTORS' % c.N_CONTOURS, 'TIP, 0., 1., 0.',
            '*End Step']
    with open(name + '.inp', 'w') as f:
        f.write('\n'.join(txt) + '\n')
    return e, len(sup), len(cl)


def main():
    if not os.path.exists(WORK_DIR):
        os.makedirs(WORK_DIR)
    os.chdir(WORK_DIR)
    if os.path.exists('run_log.txt'):
        os.remove('run_log.txt')
    c.log('Case 04 follow-up: model details vs the handbook offset   (script version 1)')
    rows = []
    for vname, opts in VARIANTS:
        for aw in CASES_AW:
            a = aw * c.W
            name = 'FU_%s_aw%03d' % (vname, int(round(aw * 100)))
            n_el, n_sup, n_load = write_input(name, a, TIP_H, **opts)
            c.log('%s: %d elements, %d support nodes, %d loaded nodes' % (name, n_el, n_sup, n_load))
            ok, wall = c.run(name)
            kh = c.k_handbook(a)
            row = {'variant': vname, 'a_over_W': '%.2f' % aw, 'elements': n_el, 'K_handbook': '%.2f' % kh}
            if ok:
                j, k1 = c.read_contours(name)
                outer = [q for q in sorted(j) if q >= 3]
                jm = sum(j[q] for q in outer) / len(outer)
                kj = math.sqrt(c.E_MOD * jm / (1 - c.NU ** 2))
                row.update({'K_from_J': '%.2f' % kj, 'err_pct': '%.3f' % (100 * (kj - kh) / kh), 'status': 'OK'})
                c.log('    K_I from J = %.2f, handbook %.2f  ->  %+.3f %%' % (kj, kh, 100 * (kj - kh) / kh))
            else:
                row['status'] = 'FAILED'
                c.log('    job failed')
            rows.append(row)
            cols = ['variant', 'a_over_W', 'elements', 'K_from_J', 'K_handbook', 'err_pct', 'status']
            with open('followup_results.csv', 'w') as f:
                f.write(','.join(cols) + '\n')
                for r in rows:
                    f.write(','.join(str(r.get(q, '')) for q in cols) + '\n')
    with open('summary.txt', 'w') as f:
        f.write('Follow-up: difference of K_I (from J) to the ASTM E399 / Srawley formula, CPE8, tip element 0.05 mm\n\n')
        for r in rows:
            f.write('%-9s a/W %s  %6s el.  K %8s  handbook %8s  %s %%\n'
                    % (r['variant'], r['a_over_W'], r['elements'], r.get('K_from_J', ''), r['K_handbook'], r.get('err_pct', '')))
    c.log(open('summary.txt').read())


if __name__ == '__main__':
    main()
