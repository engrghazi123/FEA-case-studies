# -*- coding: utf-8 -*-
"""Case 06 - hot-spot stress and SCF from the shell results (results_tjoint*/tjoint_paths.csv).

Read-out points of DNV-RP-C203 Section 4.2 (tubular joints), measured from the weld toe:
  a = 0.2 sqrt(r t)                    (all lines)
  b = 0.65 sqrt(r t)                   (brace)
  b = 0.4 (r t R T)^(1/4)              (chord crown)
  b = pi R / 36  (5 degrees of chord)  (chord saddle)
  r, t = brace radius and wall; R, T = chord radius and wall (mid-surface radii used here).
The hot-spot stress is the straight line through the stresses at a and b, extended back to the weld toe.

The shell model has no weld, so 'where is the weld toe' is a choice. Two choices are reported:
  A  'shell line'   : toe = the line where the two mid-surfaces meet (IIW advice for shells without weld)
  B  'outer surface': toe = where the brace meets the chord OUTER surface (half wall thickness away from the
                      shell line; weld size itself not added)
SCF = hot-spot stress / nominal brace stress (100 MPa). Compared with Efthymiou (DNV-RP-C203 Table B-1).
Usage: python hotspot.py [results folder]   (default results_tjoint; also results_tjoint_IPB, results_tjoint_OPB)
"""
import csv, math, sys, os
from collections import defaultdict
import numpy as np
RES = sys.argv[1] if len(sys.argv) > 1 else 'results_tjoint'
SIG = 100.0
summ = {}
for r in csv.DictReader(open(os.path.join(RES, 'tjoint_summary.csv'))):
    summ[r['joint']] = r                      # last line wins (a re-used joint can appear twice)
pts = defaultdict(list)
for r in csv.DictReader(open(os.path.join(RES, 'tjoint_paths.csv'))):
    pts[(r['joint'], r['line'], r['side'])].append((float(r['s_mm']), float(r['s1_outer_MPa'])))
# Axial load: both sides of the joint carry the same stress -> both sides are used together.
# Bending (IPB / OPB): one side is pulled, the other pushed -> each side separately, the larger hot spot is kept.
BENDING = '_IPB' in RES or '_OPB' in RES

def value_at(data, s):
    """stress at distance s: straight-line fit through the points within +-w of s (both sides of the joint)."""
    data = sorted(data)
    xs = np.array([p[0] for p in data]); ys = np.array([p[1] for p in data])
    w = max(0.5 * (xs[1:] - xs[:-1]).mean() * 3.0, 1.0) if len(xs) > 3 else 5.0
    m = np.abs(xs - s) <= w
    while m.sum() < 3 and w < 200:
        w *= 1.5; m = np.abs(xs - s) <= w
    if m.sum() < 2 or s > xs.max():
        return float('nan')
    c = np.polyfit(xs[m], ys[m], 1)
    return float(np.polyval(c, s))

rows = []
for j, r in sorted(summ.items()):
    D = float(r['D_mm']); T = float(r['T_mm']); d = float(r['d_mm']); t = float(r['t_mm'])
    Rm, rm = (D - T) / 2.0, (d - t) / 2.0
    a = 0.2 * math.sqrt(rm * t)
    b = {'brace_saddle': 0.65 * math.sqrt(rm * t), 'brace_crown': 0.65 * math.sqrt(rm * t),
         'chord_crown': 0.4 * (rm * t * Rm * T) ** 0.25, 'chord_saddle': math.pi * Rm / 36.0}
    # offset of the outer-surface toe from the shell line (choice B)
    off = {'brace_saddle': math.sqrt((D / 2.0) ** 2 - rm ** 2) - math.sqrt(Rm ** 2 - rm ** 2),
           'brace_crown': T / 2.0,
           'chord_saddle': Rm * (math.asin(min(d / 2.0 / Rm, 1.0)) - math.asin(rm / Rm)) if d / 2.0 < Rm else t / 2.0,
           'chord_crown': t / 2.0}
    out = {'joint': j, 'beta': r['beta'], 'gamma': r['gamma'], 'tau': r['tau']}
    for line in ('chord_saddle', 'chord_crown', 'brace_saddle', 'brace_crown'):
        sides = sorted(set(k[2] for k in pts if k[0] == j and k[1] == line))
        groups = [pts[(j, line, sd)] for sd in sides] if BENDING else [sum([pts[(j, line, sd)] for sd in sides], [])]
        ef = float(r['Eft_' + line])
        for tag, s0 in (('A', 0.0), ('B', off[line])):
            best = float('nan')
            for data in groups:
                if len(data) < 3:
                    continue
                sa, sb = value_at(data, s0 + a), value_at(data, s0 + b[line])
                hs = sa + (sa - sb) * a / (b[line] - a)
                if math.isnan(best) or hs > best:
                    best = hs
            out['%s_%s' % (line, tag)] = best / SIG
        out[line + '_Eft'] = ef
    rows.append(out)
cols = ['joint', 'beta', 'gamma', 'tau'] + ['%s_%s' % (l, k) for l in ('chord_saddle', 'chord_crown', 'brace_saddle', 'brace_crown') for k in ('Eft', 'A', 'B')]
with open(os.path.join(RES, 'hotspot_scf.csv'), 'w') as f:
    f.write(','.join(cols) + '\n')
    for o in rows:
        f.write(','.join([str(o[c]) if c in ('joint', 'beta', 'gamma', 'tau') else '%.3f' % o[c] for c in cols]) + '\n')
print('%-16s %s' % ('joint', '   '.join(['%-26s' % l for l in ('chord saddle Eft/A/B', 'chord crown Eft/A/B', 'brace saddle Eft/A/B', 'brace crown Eft/A/B')])))
for o in rows:
    print('%-16s %s' % (o['joint'], '   '.join(['%5.2f %5.2f %5.2f            ' % (o[l + '_Eft'], o[l + '_A'], o[l + '_B']) for l in ('chord_saddle', 'chord_crown', 'brace_saddle', 'brace_crown')])))
for l in ('chord_saddle', 'chord_crown', 'brace_saddle', 'brace_crown'):
    for k in ('A', 'B'):
        rat = [o['%s_%s' % (l, k)] / o[l + '_Eft'] for o in rows
               if not math.isnan(o['%s_%s' % (l, k)]) and not math.isnan(o[l + '_Eft'])]
        if not rat:
            continue
        print('%-13s %s: FE/Efthymiou mean %.3f, min %.3f, max %.3f' % (l, k, np.mean(rat), min(rat), max(rat)))
