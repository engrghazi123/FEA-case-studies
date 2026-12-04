"""Case 13 - dent in a monopile-like steel tube pushed by a rigid flat plate (LS-DYNA, quarter model).

Reads the LS-DYNA binout files in runs/<job>/ and writes:
  results_S10/S10_step1_results.csv    step 1: 4 D tube, 3 D/t x 3 plate widths + one element check
  results_S10b/S10b_length_study.csv   length study, first part (8 D and 12 D)
  results_S10c/S10c_length_study.csv   length study, all lengths (4 D to 24 D)

Run from the case folder:   python post/post_S10.py
Needs: numpy, lasso-python (pip install lasso-python).

Dent = plate movement - movement of the back of the tube at the same height - 10 mm start gap.
Force and energies x 4 (quarter model). DNV-RP-C204 Eq. 3.6: R = Rc c1 (w/D)^c2 with
Rc = fy t^2/4 sqrt(D/t), c1 = 22 + 1.2 B/D, c2 = 1.925/(3.5 + B/D). The DNV dent for an energy E comes from
integrating Eq. 3.6:  w = D [E (c2 + 1) / (Rc c1 D)]^(1/(c2 + 1)).
"""
import csv
import math
import os
import re
import sys

import numpy as np
from lasso.dyna import Binout

CASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RUNS = os.path.join(CASE, 'runs')
OUT = sys.argv[1] if len(sys.argv) > 1 else CASE      # optional: another output folder (for checking)
D = 1.0e4        # tube diameter, mm
GAP = 10.0       # start gap between plate and tube, mm
E_SHIP = 11.0e9  # 11 MJ in N*mm (DNV-OS-A101, bow impact)
WD = (0.05, 0.10, 0.15, 0.20)

STEP1 = ['DT080_B0p25', 'DT080_B0p5', 'DT080_B1', 'DT160_B0p25', 'DT160_B0p5', 'DT160_B1',
         'DT240_B0p25', 'DT240_B0p5', 'DT240_B1', 'DT160_B0p5_EF16']
LENGTH_B = ['DT080_B0p5', 'DT160_B0p5', 'DT240_B0p5',
            'DT080_B0p5_L8', 'DT160_B0p5_L8', 'DT240_B0p5_L8', 'DT160_B0p5_L12']
LENGTH_C = ['DT080_B0p5', 'DT080_B0p5_L8', 'DT080_B0p5_L12', 'DT080_B0p5_L16',
            'DT160_B0p5', 'DT160_B0p5_L8', 'DT160_B0p5_L12', 'DT160_B0p5_L16', 'DT160_B0p5_L24',
            'DT240_B0p5', 'DT240_B0p5_L8', 'DT240_B0p5_L12', 'DT240_B0p5_L16']


def read_job(job):
    k = os.path.join(RUNS, job, job + '.k')
    head = open(k).read(1500)
    pn, bn, fn = map(int, re.search(r'plate node (\d+), back node (\d+), front node (\d+)', head).groups())
    dt = int(re.search(r'D/t (\d+)', head).group(1))
    t = D / dt                                   # the title gives t rounded to 2 decimals
    fy = float(re.search(r'fy (\d+) MPa', head).group(1))
    bd = float(re.search(r'B/D ([\d.]+)', head).group(1))
    L = float(re.search(r'L (\d+) mm', head).group(1))
    b = Binout(os.path.join(RUNS, job, 'binout*'))
    rt = np.array(b.read('rcforc', 'time'))
    fx = np.abs(np.array(b.read('rcforc', 'x_force'))[:, 0]) * 4
    nt = np.array(b.read('nodout', 'time'))
    ids = list(b.read('nodout', 'ids'))
    ux = np.array(b.read('nodout', 'x_displacement'))
    dent = -ux[:, ids.index(pn)] + ux[:, ids.index(bn)] - GAP
    F = np.interp(nt, rt, fx)
    W = np.concatenate([[0.0], np.cumsum(0.5 * (F[1:] + F[:-1]) * np.diff(dent))])   # work on the dent, N*mm
    g = {k: np.array(b.read('glstat', k)) * (1 if k in ('time', 'energy_ratio') else 4)
         for k in ('time', 'internal_energy', 'kinetic_energy', 'hourglass_energy', 'energy_ratio')}
    Rc = fy * t * t / 4 * math.sqrt(D / t)
    c1 = 22 + 1.2 * bd
    c2 = 1.925 / (3.5 + bd)
    r = dict(job=job, dt=dt, t=t, fy=fy, bd=bd, L_D=L / D)
    for w in WD:
        if dent.max() >= w * D:
            fe = np.interp(w * D, dent, F)
            dnv = Rc * c1 * w ** c2
            r['FE_%g' % w], r['DNV_%g' % w], r['r_%g' % w] = fe / 1e6, dnv / 1e6, fe / dnv
    r['dent_fe'] = np.interp(E_SHIP, W, dent)
    r['dent_dnv'] = D * (E_SHIP * (c2 + 1) / (Rc * c1 * D)) ** (1 / (c2 + 1))
    m = g['time'] > 0.3
    ie = g['internal_energy']
    r['KE_IE_max'] = (g['kinetic_energy'][m] / ie[m]).max()
    r['KE_IE_end'] = g['kinetic_energy'][-1] / ie[-1]
    r['HG_IE'] = g['hourglass_energy'][-1] / ie[-1]
    # KE/IE while the dent is 0.02-0.07 D and from 0.10 D up to the deepest dent (note on the long tubes)
    dg = np.interp(g['time'], nt, dent)
    upto = np.arange(len(dg)) <= np.argmax(dg)
    ke = g['kinetic_energy']
    small = upto & (dg >= 0.02 * D) & (dg < 0.07 * D)
    big = upto & (dg >= 0.10 * D)
    r['KE_IE_small'] = (ke[small] / ie[small]).max()
    r['KE_IE_big'] = (ke[big] / ie[big]).max()
    return r


def wcols(r, ratio=True, dnv=True):
    out = {}
    for w in WD:
        tag = '%.2f' % w
        out['FE_MN_w' + tag] = round(r['FE_%g' % w], 2)
        if dnv:
            out['DNV_MN_w' + tag] = round(r['DNV_%g' % w], 2)
        if ratio:
            out['FE_over_DNV_w' + tag] = round(r['r_%g' % w], 3)
    return out


def write(path, rows, notes=()):
    path = os.path.join(OUT, path)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, 'w', newline='') as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
        for n in notes:
            f.write('# ' + n + '\n')
    print('written', path)


R = {j: read_job(j) for j in sorted(set(STEP1 + LENGTH_B + LENGTH_C))}

rows = []
for j in STEP1:
    r = R[j]
    row = dict(job=j, D_over_t=r['dt'], t_mm=round(r['t'], 2), fy_MPa=r['fy'], B_over_D=r['bd'], L_over_D=r['L_D'])
    row.update(wcols(r))
    row.update(dent_11MJ_FE_mm=round(r['dent_fe']), dent_11MJ_DNV_mm=round(r['dent_dnv']),
               ratio_11MJ=round(r['dent_fe'] / r['dent_dnv'], 2),
               KE_IE_max_after_0p3s=round(r['KE_IE_max'], 3), HG_IE_end=round(r['HG_IE'], 4))
    rows.append(row)
write('results_S10/S10_step1_results.csv', rows)

rows = []
for j in LENGTH_B:
    r = R[j]
    row = dict(job=j, D_over_t=r['dt'], L_over_D=r['L_D'], t_mm=round(r['t'], 2), fy_MPa=r['fy'])
    row.update(wcols(r))
    long_tube = r['L_D'] > 4
    row.update(dent_11MJ_FE_mm=round(r['dent_fe']), dent_11MJ_DNV_mm=round(r['dent_dnv']),
               dent_ratio=round(r['dent_fe'] / r['dent_dnv'], 2),
               KE_IE_max_after_0p3s=round(r['KE_IE_max'], 3) if long_tube else '',
               KE_IE_end=round(r['KE_IE_end'], 3) if long_tube else '',
               HG_IE_end=round(r['HG_IE'], 4) if long_tube else '')
    rows.append(row)
write('results_S10b/S10b_length_study.csv', rows)

rows = []
for j in LENGTH_C:
    r = R[j]
    row = dict(job=j, D_over_t=r['dt'], L_over_D=r['L_D'])
    row.update({k: v for k, v in wcols(r, ratio=False, dnv=False).items()})
    row.update({k: v for k, v in wcols(r, dnv=False).items() if k.startswith('FE_over')})
    row.update(dent_11MJ_FE_mm=round(r['dent_fe']), dent_11MJ_DNV_mm=round(r['dent_dnv']),
               ratio_11MJ=round(r['dent_fe'] / r['dent_dnv'], 2))
    rows.append(row)
longs = [R[j] for j in LENGTH_C if R[j]['L_D'] >= 8]
ks = [100 * r['KE_IE_small'] for r in longs]
kb = sorted(((100 * r['KE_IE_big'], r['job']) for r in longs), reverse=True)
notes = ['Note: kinetic / internal energy in the 8-24 D tubes (push at 2.5 m/s): %.0f-%.0f %% while the dent is 0.02-0.07 D '
         '-> small-dent forces of long tubes are not quasi-static and are not used. From 0.10 D on: at most %.0f %% '
         '(%s), the others at most %.0f %%.' % (min(ks), max(ks), kb[0][0], kb[0][1], kb[1][0])]
write('results_S10c/S10c_length_study.csv', rows, notes)
