# -*- coding: utf-8 -*-
"""Hot-spot SCFs from the ANSYS read-out lines (NAME_lines_ansys.csv), corner nodes only.
ANSYS stores no stress at midside nodes; the first run repeated the previous value there."""
import csv, math, os
T = 1000 / 24; t = T / 2; rm = 300 - t / 2; Rm = 500 - T / 2; a = .2 * math.sqrt(rm * t)
B = [math.pi * Rm / 36, .4 * (rm * t * Rm * T) ** .25] + [.65 * math.sqrt(rm * t)] * 2
E = [6.10651, 2.48824, 6.19784, 2.52521]
K = ['chord_saddle', 'chord_crown', 'brace_saddle', 'brace_crown']
def ip(L, x):
    for (d1, s1), (d2, s2) in zip(L, L[1:]):
        if d1 <= x <= d2: return s1 + (s2 - s1) * (x - d1) / (d2 - d1)
out = [['run'] + [k + s for k in K for s in ('_ANSYS', '_ratio_Efthymiou')]]
for n in ['TJ_A_open_fillet', 'TJ_B_intact_fillet', 'TJ_C_intact_flat', 'TJ_D_intact_flat_fine']:
    corner = {}                                   # every second node of each line, starting at the toe
    for r in csv.DictReader(open(n + '_lines.csv')): corner.setdefault(r['line'], []).append(int(r['node']))
    keep = {x for v in corner.values() for x in v[::2]}
    R = [[float(v) for v in r] for r in csv.reader(open(n + '_lines_ansys.csv'))]; o = [n]
    for k in range(4):
        L = [(r[2], r[3]) for r in R if r[0] == k + 1 and int(r[1]) in keep]
        sa, sb = ip(L, a), ip(L, B[k]); h = (sa + (sa - sb) * a / (B[k] - a)) / 100
        o += ['%.3f' % h, '%.3f' % (h / E[k])]
    out.append(o)
csv.writer(open('hotspot_scf_ansys.csv', 'w', newline='')).writerows(out)
for r in out: print(','.join(r))
