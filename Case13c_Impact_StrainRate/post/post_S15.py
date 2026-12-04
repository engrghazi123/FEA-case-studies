"""Case 13c (S15): dent, force and energy checks of the strain-rate runs, compared with Case 13 step 2 (no strain rate).
Run from the case folder:  python post/post_S15.py   (needs numpy, lasso-python). Writes results_S15/S15_results.csv."""
import csv, os, re
import numpy as np
from lasso.dyna import Binout
CASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RUNS = os.path.join(CASE, 'runs')
GAP = 10.0
BASE = {'IMP_BOW_11MJ': 1006.0, 'IMP_BOW_25MJ': 1486.0}     # Case 13 step 2 dents without strain rate (results_S10s2)
JOBS = [('IMP_BOW_11MJ_C40', 'IMP_BOW_11MJ', 40.4), ('IMP_BOW_11MJ_C3200', 'IMP_BOW_11MJ', 3200.0),
        ('IMP_BOW_25MJ_C3200', 'IMP_BOW_25MJ', 3200.0)]
rows = []
for job, base, C in JOBS:
    head = open(os.path.join(RUNS, job, job + '.k')).read(1500)
    plate, back = map(int, re.search(r'plate node (\d+), back node (\d+)', head).groups())
    energy = float(re.search(r'\(([\d.]+) MJ\)', head).group(1))
    dnv = float(re.search(r'dent for this energy: (\d+) mm', head).group(1))
    b = Binout(os.path.join(RUNS, job, 'binout*'))
    t = np.array(b.read('nodout', 'time')); ids = list(b.read('nodout', 'ids'))
    ux = np.array(b.read('nodout', 'x_displacement')); vx = np.array(b.read('nodout', 'x_velocity'))
    dent = -ux[:, ids.index(plate)] + ux[:, ids.index(back)] - GAP
    vs = -vx[:, ids.index(plate)]
    F = np.abs(np.array(b.read('rcforc', 'x_force'))); F = F[:, 0] if F.ndim > 1 else F
    gt = np.array(b.read('glstat', 'time')); er = np.array(b.read('glstat', 'energy_ratio'))
    ie = np.array(b.read('glstat', 'internal_energy')); hg = np.array(b.read('glstat', 'hourglass_energy'))
    i = int(np.argmax(dent)); k = int(np.argmax(vs <= 0))
    m = (gt > 0.005) & (gt <= 1.0)
    r = dict(run=job, C_per_s=C, energy_MJ=energy, dent_max_mm=round(dent.max()), dent_no_rate_mm=BASE[base],
             change_vs_no_rate_pct=round(100 * (dent.max() / BASE[base] - 1), 1), dent_DNV_mm=round(dnv),
             FE_over_DNV=round(dent.max() / dnv, 2), time_dent_max_s=round(t[i], 2), force_max_MN=round(F.max() / 1e6, 1),
             ship_stops_s=round(t[k], 2), energy_ratio_0_1s='%.3f-%.3f' % (er[m].min(), er[m].max()),
             HG_IE_at_1s='%.4f' % (np.interp(1.0, gt, hg) / np.interp(1.0, gt, ie)))
    rows.append(r); print(r)
os.makedirs(os.path.join(CASE, 'results_S15'), exist_ok=True)
with open(os.path.join(CASE, 'results_S15', 'S15_results.csv'), 'w', newline='') as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
