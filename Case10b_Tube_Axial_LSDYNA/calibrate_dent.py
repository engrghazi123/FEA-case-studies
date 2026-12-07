# -*- coding: utf-8 -*-
"""
Dent (imperfection) calibration for GMNIA, prEN 1993-1-6 - as in Sadowski & Seidel (2023), Section 8.

A buckling mode is used as the dent shape. The standard limits the depth of a dent that a straight
gauge of length l_g would measure (tolerance amplitude delta_0 = U0 * l_g; U0 = 0.006 / 0.010 / 0.016 for
quality classes A / B / C). A buckling mode scaled to a peak of 1 mm shows a gauge depth delta_m that is
usually larger than 1 mm, because the gauge spans a bulge and the dips next to it. So:
      c_delta = 1 / delta_m      and      dent scale factor  SF = s * delta_0 * c_delta     [mm]
(the paper writes SF = s * delta_0 * c_SF * c_delta; c_SF = 1 here because the mode is scaled to a peak of 1).

This file can be used in two ways:
  1. As a check, with  abaqus python calibrate_dent.py <odb> <mode> <r_mm> <t_mm>
     e.g. on the 8-MW benchmark:  abaqus python calibrate_dent.py results_2024/LBA_m100_LC1.odb 1 2750 15
     The paper gives delta_m = 1.75 (+1) and 1.86 (-1), i.e. c_delta = 0.57 and 0.54.
  2. Imported by the IEA 15 MW Step 2 script (function calibrate()).
Meridional gauge l_gx = 4*sqrt(r*t) only (as in the paper for bending).  Works with Python 2 and 3.
"""
from __future__ import print_function
import math
import sys

U0 = {'A': 0.006, 'B': 0.010, 'C': 0.016}


def read_mode(odb_path, mode_no, instance='TOWER-1', step='LBA'):
    """Returns (eigenvalue, coords {label: (x,y,z)}, disp {label: (ux,uy,uz)}) of the given mode."""
    import re
    from odbAccess import openOdb
    odb = openOdb(odb_path, readOnly=True)
    try:
        inst = odb.rootAssembly.instances[instance]
        coords = dict((n.label, tuple(n.coordinates)) for n in inst.nodes)
        k = 0
        for fr in odb.steps[step].frames:
            mt = re.search(r'EigenValue\s*=\s*([-+0-9.Ee]+)', fr.description)
            if not mt:
                continue
            k += 1
            if k == mode_no:
                disp = dict((v.nodeLabel, tuple(v.data)) for v in fr.fieldOutputs['U'].getSubset(region=inst).values)
                return float(mt.group(1)), coords, disp
    finally:
        odb.close()
    raise RuntimeError('mode %d not found in %s' % (mode_no, odb_path))


def radial(c, u):
    r0 = math.sqrt(c[0] ** 2 + c[2] ** 2)
    if r0 < 1.0:
        return None
    return (c[0] * u[0] + c[2] * u[2]) / r0          # small-displacement radial component


def meridian_profile(coords, disp):
    """Peak radial displacement and the meridian (line along the tower) through it, normalised so peak = +1."""
    best_lab, best = None, 0.0
    for lab, u in disp.items():
        w = radial(coords[lab], u)
        if w is not None and abs(w) > abs(best):
            best_lab, best = lab, w
    cp = coords[best_lab]
    th0 = math.atan2(cp[2], cp[0])
    prof = []
    for lab, u in disp.items():
        c = coords[lab]
        r0 = math.sqrt(c[0] ** 2 + c[2] ** 2)
        if r0 < 1.0:
            continue
        d = math.atan2(c[2], c[0]) - th0
        d = (d + math.pi) % (2 * math.pi) - math.pi
        if abs(d) * r0 < 1.0:                           # within 1 mm of the meridian through the peak
            prof.append((c[1], radial(c, u) / best))
    prof.sort()
    return best, cp, prof


def _grid(prof, step=None):
    ys = [p[0] for p in prof]
    ws = [p[1] for p in prof]
    if step is None:
        step = min([ys[i + 1] - ys[i] for i in range(len(ys) - 1) if ys[i + 1] > ys[i]]) / 2.0

    def w_at(y):
        lo, hi = 0, len(ys) - 1
        while hi - lo > 1:
            mid = (lo + hi) // 2
            if ys[mid] <= y:
                lo = mid
            else:
                hi = mid
        if ys[hi] == ys[lo]:
            return ws[lo]
        return ws[lo] + (ws[hi] - ws[lo]) * (y - ys[lo]) / (ys[hi] - ys[lo])

    n = int((ys[-1] - ys[0]) / step)
    grid = [ys[0] + i * step for i in range(n + 1)]
    return grid, [w_at(y) for y in grid], step


def _upper_hull_gap(xs, ws):
    """A straight rod resting on the profile from outside touches its upper convex hull;
    returns the largest gap between the rod (hull) and the profile."""
    hull = []
    for i in range(len(xs)):
        while len(hull) >= 2:
            i1, i2 = hull[-2], hull[-1]
            if (xs[i2] - xs[i1]) * (ws[i] - ws[i1]) - (ws[i2] - ws[i1]) * (xs[i] - xs[i1]) >= 0:
                hull.pop()
            else:
                break
        hull.append(i)
    gap = 0.0
    for a, b in zip(hull[:-1], hull[1:]):
        for k in range(a + 1, b):
            g = ws[a] + (ws[b] - ws[a]) * (xs[k] - xs[a]) / (xs[b] - xs[a]) - ws[k]
            if g > gap:
                gap = g
    return gap


def gauge_depth(prof, lg, step=None, method='rod'):
    """Largest gap between a straight gauge of length lg and the profile, gauge on the outer surface
    (gap measured towards the inside).
      method 'ends': the two gauge ends lie on the surface (gap below the chord)
      method 'rod' : the gauge rests on the highest points under it (upper convex hull) - like a real ruler"""
    grid, wg, step = _grid(prof, step)
    m = int(round(lg / step))
    best, where = 0.0, None
    for i in range(0, len(grid) - m):
        if method == 'ends':
            w1, w2 = wg[i], wg[i + m]
            g = max([w1 + (w2 - w1) * k / float(m) - wg[i + k] for k in range(1, m)] + [0.0])
        else:
            g = _upper_hull_gap(grid[i:i + m + 1], wg[i:i + m + 1])
        if g > best:
            best, where = g, (grid[i], grid[i + m])
    return best, where


def meridians_near_peak(coords, disp, n_side, window):
    """Profiles (normalised by the peak) along the meridian through the peak and n_side neighbours each side,
    limited to +-window around the peak height. Returns peak, peak coords, [(offset, profile)]."""
    best_lab, best = None, 0.0
    for lab, u in disp.items():
        w = radial(coords[lab], u)
        if w is not None and abs(w) > abs(best):
            best_lab, best = lab, w
    cp = coords[best_lab]
    th0 = math.atan2(cp[2], cp[0])
    groups = {}
    for lab, u in disp.items():
        c = coords[lab]
        r0 = math.sqrt(c[0] ** 2 + c[2] ** 2)
        if r0 < 1.0 or abs(c[1] - cp[1]) > window:
            continue
        key = round(math.atan2(c[2], c[0]), 6)
        groups.setdefault(key, []).append((c[1], radial(c, u) / best))
    angles = sorted(groups)
    def dist(a):
        d = a - th0
        return (d + math.pi) % (2 * math.pi) - math.pi
    i0 = min(range(len(angles)), key=lambda i: abs(dist(angles[i])))
    out = []
    for k in range(-n_side, n_side + 1):
        a = angles[(i0 + k) % len(angles)]
        out.append((k, sorted(groups[a])))
    return best, cp, out


GAUGE_METHOD = 'rod'      # chosen after the 8-MW check (see README / dent_calibration.txt)
GAUGE_ALL_MERIDIANS = True
N_SIDE = 8                # meridians checked on each side of the peak


def calibrate(coords, disp, r_mm, t_mm, method=None, all_meridians=None):
    """Returns peak info, gauge length and c_delta for the mode as computed (+1) and reversed (-1)."""
    method = method or GAUGE_METHOD
    all_meridians = GAUGE_ALL_MERIDIANS if all_meridians is None else all_meridians
    lg = 4.0 * math.sqrt(r_mm * t_mm)
    peak, cp, profs = meridians_near_peak(coords, disp, N_SIDE if all_meridians else 0, 3.0 * lg)
    res = {'peak': peak, 'peak_y': cp[1], 'n_profile': len(profs[0][1]), 'lg': lg, 'method': method,
           'all_meridians': all_meridians, 'delta_m': {}, 'c_delta': {}, 'gauge_at': {}, 'meridian': {}}
    for sg in (+1, -1):
        best = (0.0, None, 0)
        for k, prof in profs:
            d, wh = gauge_depth([(y, sg * w) for y, w in prof], lg, method=method)
            if d > best[0]:
                best = (d, wh, k)
        res['delta_m'][sg], res['gauge_at'][sg], res['meridian'][sg] = best
        res['c_delta'][sg] = 1.0 / best[0]
    return res


def scale_factor(cal, sign, fqc):
    """Dent amplitude SF [mm] to multiply the mode (peak normalised to 1) with; sign +1 = as computed."""
    delta0 = U0[fqc] * cal['lg']
    return sign * delta0 * cal['c_delta'][sign]


if __name__ == '__main__':
    if len(sys.argv) < 5:
        print('usage: abaqus python calibrate_dent.py <odb> <mode> <r_mm> <t_mm>')
        sys.exit(1)
    odb_path, mode_no, r, t = sys.argv[1], int(sys.argv[2]), float(sys.argv[3]), float(sys.argv[4])
    ev, coords, disp = read_mode(odb_path, mode_no)
    lines = ['Dent calibration for %s, mode %d (eigenvalue %.4f)' % (odb_path, mode_no, ev)]
    for method in ('ends', 'rod'):
        for allm in (False, True):
            cal = calibrate(coords, disp, r, t, method=method, all_meridians=allm)
            lines.append('gauge "%s", %s: delta_m %+d: %.3f (meridian %+d), %+d: %.3f (meridian %+d)  ->  c_delta %.3f / %.3f'
                         % (method, 'max over %d meridians' % (2 * N_SIDE + 1) if allm else 'peak meridian only',
                            +1, cal['delta_m'][+1], cal['meridian'][+1], -1, cal['delta_m'][-1], cal['meridian'][-1],
                            cal['c_delta'][+1], cal['c_delta'][-1]))
    cal = calibrate(coords, disp, r, t)
    lines.append('')
    lines.append('USED (gauge "%s", %s):' % (cal['method'], 'all meridians' if cal['all_meridians'] else 'peak meridian'))
    lines.append('peak radial displacement %.4f at y = %.1f mm; %d points on the meridian' % (cal['peak'], cal['peak_y'], cal['n_profile']))
    lines.append('gauge length l_gx = 4*sqrt(r*t) = 4*sqrt(%g*%g) = %.1f mm' % (r, t, cal['lg']))
    for s_ in (+1, -1):
        lines.append('sign %+d: gauge depth delta_m = %.3f (peak = 1)  ->  c_delta = %.3f   (gauge from y = %.0f to %.0f mm)'
                     % (s_, cal['delta_m'][s_], cal['c_delta'][s_], cal['gauge_at'][s_][0], cal['gauge_at'][s_][1]))
    for q in ('A', 'B', 'C'):
        lines.append('class %s: delta_0 = %.2f mm,  SF(+1) = %+.3f mm,  SF(-1) = %+.3f mm'
                     % (q, U0[q] * cal['lg'], scale_factor(cal, +1, q), scale_factor(cal, -1, q)))
    lines.append('8-MW paper (LC1, mode 1): delta_m = 1.75 / 1.86, c_delta = 0.57 / 0.54, SF = 2.79 / 4.65 / 7.44 (+1), -2.63 (-1, A)')
    txt = '\n'.join(lines)
    print(txt)
    with open('calibrate_dent_result.txt', 'w') as f:
        f.write(txt + '\n')
