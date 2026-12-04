"""Case 12 - axial crushing of 6 square steel tubes (LS-DYNA).

Reads the LS-DYNA binout files in runs/<job>/ and writes the three result tables:
  results_S9/S9_results.csv    sharp corners, perfectly plastic (PP) and with hardening (HD)
  results_S9b/S9b_results.csv  rounded corners (R = 2 t), soft contact, mesh check
  results_S9c/S9c_results.csv  rounded corners with stronger cold-formed corners (EN 1993-1-3)

Run from the case folder:   python post/post_S9.py
Needs: numpy, lasso-python (pip install lasso-python).
"""
import csv
import glob
import os
import sys

import numpy as np
from lasso.dyna import Binout

HERE = os.path.dirname(os.path.abspath(__file__))
CASE = os.path.dirname(HERE)
RUNS = os.path.join(CASE, 'runs')
OUT = sys.argv[1] if len(sys.argv) > 1 else CASE      # optional: another output folder (for checking)

# Tests: Park, Cho & Kim, Materials 2022, 15, 2107 (CC BY 4.0)
# tube: (width b mm, wall t mm, yield fy MPa, tensile fu MPa, peak force Pu kN, mean force Pm kN)
TESTS = {'US1': (100.0, 2.2, 286.1, 351.9, 231.3, 60.6),
         'US2': (100.0, 2.8, 310.8, 363.3, 337.1, 101.0),
         'US3': (100.0, 3.0, 299.3, 351.2, 361.6, 106.2),
         'US4': (100.0, 4.2, 366.8, 450.8, 626.0, 271.6),
         'US5': (75.0, 2.1, 328.5, 399.4, 193.1, 59.0),
         'US6': (75.0, 3.2, 427.6, 477.2, 404.7, 148.4)}
TUBES = sorted(TESTS)
V = 1000.0      # plate speed, mm/s (= 1 m/s)
T_RAMP = 0.01   # speed ramp time, s (same as in tube_crush_k.py)
D_MEAN = 295.0  # crushing length for the mean force, mm


def plate_travel(t):
    """Plate displacement (mm) from the prescribed speed: smooth ramp, then constant speed."""
    t = np.asarray(t)
    return np.where(t < T_RAMP, V * t * t / (2 * T_RAMP), V * (t - T_RAMP / 2))


def read_job(job):
    """Peak force, mean force and energy checks of one run (None if the run is missing)."""
    files = glob.glob(os.path.join(RUNS, job, 'binout*'))
    if not files:
        return None
    b = Binout(os.path.join(RUNS, job, 'binout*'))
    t = np.array(b.read('spcforc', 'time'))
    F = np.abs(np.array(b.read('spcforc', 'z_resultant'))) / 1000.0          # kN
    d = plate_travel(t)
    E = np.concatenate([[0.0], np.cumsum(0.5 * (F[1:] + F[:-1]) * np.diff(d))])  # kN*mm = J
    g = {k: np.array(b.read('glstat', k)) for k in
         ('time', 'internal_energy', 'kinetic_energy', 'hourglass_energy', 'energy_ratio')}
    keys = b.read('glstat')
    si = np.array(b.read('glstat', 'sliding_interface_energy')) if 'sliding_interface_energy' in keys else None
    m = g['time'] > 0.02                                                     # after the start-up
    ie = np.maximum(g['internal_energy'][m], 1.0)
    r = dict(Pu=F.max(), d_end=d[-1],
             KE_IE=(g['kinetic_energy'][m] / ie).max(),
             HG_IE=g['hourglass_energy'][-1] / g['internal_energy'][-1],
             ER_max=g['energy_ratio'][m].max())
    for dd in (150.0, D_MEAN):
        if d[-1] >= dd - 0.5:                  # the runs stop at 294.9 mm: use the real end, no extrapolation
            de = min(dd, d[-1])
            r['Pm%d' % dd] = np.interp(de, d, E) / de
            r['Pu%d' % dd] = F[d <= de].max()
    if si is not None:
        r['SI_IE_min'] = (si[m] / ie).min()
    return r


def pct(a, b):
    return round(100.0 * (a / b - 1.0), 1)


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


R = {}
for tube in TUBES:
    for v in ('PP', 'HD', 'HD_R2', 'HD_R2C', 'PP_S'):
        r = read_job(tube + '_' + v)
        if r:
            R[tube + '_' + v] = r
for job in ('US1_PP_M2p5', 'US1_PP_M2p5_S'):
    r = read_job(job)
    if r:
        R[job] = r

# ---- S9: sharp corners, PP and HD; hand check Abramowicz & Jones (1984), K = 13.06
rows = []
for s in TUBES:
    b, t, fy, fu, pu, pm = TESTS[s]
    aj = 13.06 * 0.5 * (fy + fu) * t ** (5 / 3) * b ** (1 / 3) / 1000.0
    pp, hd = R[s + '_PP'], R[s + '_HD']
    rows.append(dict(tube=s, b_mm=b, t_mm=t, fy=fy, fu=fu, test_Pu_kN=pu, test_Pm_kN=pm,
                     AJ1984_Pm_kN=round(aj, 1), PP_Pu=round(pp['Pu'], 1), PP_Pm=round(pp['Pm295'], 1),
                     HD_Pu=round(hd['Pu'], 1), HD_Pm=round(hd['Pm295'], 1),
                     PP_energy_ratio_max=round(pp['ER_max'], 3), HD_energy_ratio_max=round(hd['ER_max'], 3)))
write('results_S9/S9_results.csv', rows)

# ---- S9b: rounded corners (outer radius 2 t), hardening
rows = []
for s in TUBES:
    b, t, fy, fu, pu, pm = TESTS[s]
    hd, r2 = R[s + '_HD'], R[s + '_HD_R2']
    rows.append(dict(tube=s, test_Pu_kN=pu, test_Pm_kN=pm,
                     HD_sharp_Pu=round(hd['Pu'], 1), HD_sharp_Pm=round(hd['Pm295'], 1),
                     HD_sharp_Pm_vs_test_pct=pct(hd['Pm295'], pm),
                     HD_R2_Pu=round(r2['Pu'], 1), HD_R2_Pm=round(r2['Pm295'], 1),
                     HD_R2_Pm_vs_test_pct=pct(r2['Pm295'], pm),
                     R2_vs_sharp_Pm_pct=pct(r2['Pm295'], hd['Pm295']),
                     HD_R2_sliding_energy_min_pct_of_IE=round(100 * r2['SI_IE_min'], 1)))
notes = []
if 'US6_PP_S' in R:
    notes.append('Soft contact re-run (perfectly plastic): US6_PP_S Pm %.1f kN (old %.1f), energy ratio up to %.2f'
                 % (R['US6_PP_S']['Pm295'], R['US6_PP']['Pm295'], R['US6_PP_S']['ER_max']))
if 'US4_PP_S' in R:
    notes.append('US4_PP_S stopped at %.0f mm (out-of-range rotational velocities)' % R['US4_PP_S']['d_end'])
if 'US1_PP_M2p5_S' in R and 'Pm150' in R['US1_PP_M2p5_S']:
    m2, p5 = R['US1_PP_M2p5_S'], R['US1_PP']
    notes.append('Mesh check US1 PP 2.5 mm, soft contact + mass scaling: Pm over 150 mm %.1f kN vs %.1f kN with the '
                 '5 mm mesh (%+.0f %%), peak %.1f vs %.1f kN' % (m2['Pm150'], p5['Pm150'],
                                                             100 * (m2['Pm150'] / p5['Pm150'] - 1), m2['Pu150'], p5['Pu150']))
write('results_S9b/S9b_results.csv', rows, notes)

# ---- S9c: rounded corners + stronger cold-formed corners
rows = []
for s in TUBES:
    b, t, fy, fu, pu, pm = TESTS[s]
    r2, c = R[s + '_HD_R2'], R[s + '_HD_R2C']
    rows.append(dict(tube=s, test_Pm_kN=pm, R2_Pm=round(r2['Pm295'], 1), R2C_Pm=round(c['Pm295'], 1),
                     R2C_vs_test_pct=pct(c['Pm295'], pm), R2C_vs_R2_pct=pct(c['Pm295'], r2['Pm295']),
                     test_Pu_kN=pu, R2C_Pu=round(c['Pu'], 1), R2C_Pu_vs_test_pct=pct(c['Pu'], pu),
                     KE_IE_max=round(c['KE_IE'], 4), energy_ratio_max=round(c['ER_max'], 3),
                     sliding_energy_min_pct_IE=round(100 * c['SI_IE_min'], 1)))
write('results_S9c/S9c_results.csv', rows)
