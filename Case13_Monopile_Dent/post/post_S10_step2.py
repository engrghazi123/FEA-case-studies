"""Case 13 step 2 - ship impact on the IEA 15 MW monopile (LS-DYNA, full shell model).

Reads runs/<job>/binout* and writes results_S10s2/S10_step2_results.csv.
Run from the case folder:   python post/post_S10_step2.py
Needs: numpy, lasso-python (pip install lasso-python).

Dent = plate movement - movement of the back of the monopile at the impact height - 10 mm start gap.
The results are taken at the deepest dent. After about 1.2 s (free vibration of the tower) the energy balance
drifts (energy ratio up to 1.5), so the end state is not used.
"""
import csv
import os
import re
import sys

import numpy as np
from lasso.dyna import Binout

CASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RUNS = os.path.join(CASE, 'runs')
OUT = sys.argv[1] if len(sys.argv) > 1 else CASE      # optional: another output folder (for checking)
GAP = 10.0
T_IMPACT = 1.0   # s: the energy check is made over the impact, 0-1.0 s
JOBS = {'IMP_BOW_11MJ': 'Bow, 11 MJ (5500 t, 2 m/s)',
        'IMP_SIDE_14MJ': 'Sideways, 14 MJ (7000 t, 2 m/s)',
        'IMP_BOW_25MJ': 'Bow, 24.75 MJ (5500 t, 3 m/s)'}

rows = []
for job, label in JOBS.items():
    head = open(os.path.join(RUNS, job, job + '.k')).read(1200)
    plate, back = map(int, re.search(r'plate node (\d+), back node (\d+)', head).groups())
    energy = float(re.search(r'\(([\d.]+) MJ\)', head).group(1))
    dnv = float(re.search(r'dent for this energy: (\d+) mm', head).group(1))
    b = Binout(os.path.join(RUNS, job, 'binout*'))
    nt = np.array(b.read('nodout', 'time'))
    ids = list(b.read('nodout', 'ids'))
    ux = np.array(b.read('nodout', 'x_displacement'))
    vx = np.array(b.read('nodout', 'x_velocity'))
    dent = -ux[:, ids.index(plate)] + ux[:, ids.index(back)] - GAP
    v_ship = -vx[:, ids.index(plate)]
    F = np.abs(np.array(b.read('rcforc', 'x_force')))
    F = F[:, 0] if F.ndim > 1 else F
    gt = np.array(b.read('glstat', 'time'))
    er = np.array(b.read('glstat', 'energy_ratio'))
    i = int(np.argmax(dent))
    k = int(np.argmax(v_ship <= 0))
    m = (gt > 0.005) & (gt <= T_IMPACT)
    rows.append(dict(run=job, case=label, energy_MJ=energy, dent_max_FE_mm=round(dent.max()), dent_DNV_mm=round(dnv),
                     FE_over_DNV=round(dent.max() / dnv, 2), time_dent_max_s=round(nt[i], 2),
                     force_max_MN=round(F.max() / 1e6, 1), ship_stops_s=round(nt[k], 2),
                     energy_ratio_during_impact='%.3f (0-%.1f s)' % (er[m].max(), T_IMPACT),
                     note='after about 1.2 s (free vibration) the energy balance drifts: end state not used'))
    print(job, 'dent %.0f mm (DNV %.0f), at %.2f s, force max %.1f MN, ship stops %.2f s, energy ratio %.3f-%.3f'
          % (dent.max(), dnv, nt[i], F.max() / 1e6, nt[k], er[m].min(), er[m].max()))

path = os.path.join(OUT, 'results_S10s2', 'S10_step2_results.csv')
os.makedirs(os.path.dirname(path), exist_ok=True)
with open(path, 'w', newline='') as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0]))
    w.writeheader()
    w.writerows(rows)
print('written', path)
