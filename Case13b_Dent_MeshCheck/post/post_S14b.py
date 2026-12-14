"""Case 13b (S14b) - ELFORM 16 re-runs of the fine meshes; compares with S14 (ELFORM 2) and Case 13.
(S14) - mesh check of the Case 13 dent: the same tubes with elements 1/2 (M2) and 1/4 (M4) of the
Case 13 size h = 0.172 sqrt(R t). Reads runs/<job>/binout* (same method as Case 13 post_S10.py) and compares with the
Case 13 results (normal mesh) from ../Case13_Monopile_Dent/results_S10c/S10c_length_study.csv.
Writes results_S14/S14_mesh_check.csv.   Run from the case folder: python post/post_S14.py  (numpy, lasso-python)"""
import csv, math, os, re
import numpy as np
from lasso.dyna import Binout

CASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RUNS = os.path.join(CASE, '..', 'S14b_Case13b_Dent_EF16', 'runs')
BASE = os.path.join(CASE, '..', 'Case13_Monopile_Dent', 'results_S10c', 'S10c_length_study.csv')
D, GAP, E_SHIP = 1.0e4, 10.0, 11.0e9
WD = (0.05, 0.10, 0.15, 0.20)
JOBS = [('DT160_B0p5_M2', 'DT160_B0p5', 2), ('DT160_B0p5_M4', 'DT160_B0p5', 4),
        ('DT160_B0p5_L16_M2', 'DT160_B0p5_L16', 2), ('DT240_B0p5_L16_M2', 'DT240_B0p5_L16', 2)]


def read_job(job):
    head = open(os.path.join(RUNS, job, job + '.k')).read(1500)
    pn, bn, fn = map(int, re.search(r'plate node (\d+), back node (\d+), front node (\d+)', head).groups())
    dt = int(re.search(r'D/t (\d+)', head).group(1))
    h = float(re.search(r' h ([\d.]+) mm', head).group(1))
    t = D / dt
    fy = float(re.search(r'fy (\d+) MPa', head).group(1))
    bd = float(re.search(r'B/D ([\d.]+)', head).group(1))
    b = Binout(os.path.join(RUNS, job, 'binout*'))
    rt = np.array(b.read('rcforc', 'time'))
    fx = np.abs(np.array(b.read('rcforc', 'x_force'))[:, 0]) * 4
    nt = np.array(b.read('nodout', 'time'))
    ids = list(b.read('nodout', 'ids'))
    ux = np.array(b.read('nodout', 'x_displacement'))
    dent = -ux[:, ids.index(pn)] + ux[:, ids.index(bn)] - GAP
    F = np.interp(nt, rt, fx)
    W = np.concatenate([[0.0], np.cumsum(0.5 * (F[1:] + F[:-1]) * np.diff(dent))])
    g = {k: np.array(b.read('glstat', k)) for k in ('time', 'internal_energy', 'kinetic_energy', 'hourglass_energy')}
    Rc = fy * t * t / 4 * math.sqrt(D / t)
    c1, c2 = 22 + 1.2 * bd, 1.925 / (3.5 + bd)
    r = dict(dt=dt, h=h, t=t, fy=fy, bd=bd, dent_max=dent.max())
    for w in WD:
        r['FE_%g' % w] = np.interp(w * D, dent, F) / 1e6 if dent.max() >= w * D else float('nan')
    r['dent_fe'] = np.interp(E_SHIP, W, dent) if W[-1] >= E_SHIP else float('nan')
    r['dent_dnv'] = D * (E_SHIP * (c2 + 1) / (Rc * c1 * D)) ** (1 / (c2 + 1))
    ie = g['internal_energy']
    dg = np.interp(g['time'], nt, dent)
    upto = np.arange(len(dg)) <= np.argmax(dg)
    big = upto & (dg >= 0.10 * D)
    r['KE_IE_big'] = (g['kinetic_energy'][big] / ie[big]).max() if big.any() else float('nan')
    r['HG_IE'] = g['hourglass_energy'][-1] / ie[-1]
    return r



S14 = {r['job']: r for r in csv.DictReader(open(os.path.join(CASE, 'results_S14', 'S14_mesh_check.csv')))}
base = {row['job']: row for row in csv.DictReader(l for l in open(BASE) if not l.startswith('#'))}
rows = []
for job, s14, m in (('DT160_B0p5_M2_EF16', 'DT160_B0p5_M2', 2), ('DT160_B0p5_M4_EF16', 'DT160_B0p5_M4', 4)):
    r = read_job(job)
    bb = base['DT160_B0p5']; o = S14[s14]
    row = dict(job=job, mesh='h / %d' % m, element='ELFORM 16')
    for w in WD:
        tag = '%.2f' % w
        row['F_MN_w%s_case13' % tag] = float(bb['FE_MN_w' + tag])
        row['F_MN_w%s_EF2' % tag] = float(o['F_MN_w%s_fine' % tag])
        row['F_MN_w%s_EF16' % tag] = round(r['FE_%g' % w], 2)
    row.update(dent_11MJ_case13_mm=float(bb['dent_11MJ_FE_mm']), dent_11MJ_EF2_mm=float(o['dent_11MJ_fine_mm']),
               dent_11MJ_EF16_mm=round(r['dent_fe']) if r['dent_fe'] == r['dent_fe'] else 'not reached',
               HG_IE_end=round(r['HG_IE'], 4), dent_max_mm=round(r['dent_max']))
    rows.append(row); print(row)
with open(os.path.join(CASE, 'results_S14', 'S14b_EF16_check.csv'), 'w', newline='') as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
print('written results_S14/S14b_EF16_check.csv')
