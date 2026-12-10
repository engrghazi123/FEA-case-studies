"""Case 13c (S15): dent depth and contact force against time for the three strain-rate runs and the two Case 13
runs without strain rate (for the chart). Run from the Case13c folder:  python post/post_S15_curves.py
Needs numpy and lasso-python. Run folders: runs/ (this case) and ../Case13_Monopile_Dent/runs (Case 13); set
S15_RUNS / CASE13_RUNS to change them. Writes results_S15/S15_curves.csv (every second output point)."""
import csv, os
import numpy as np
from lasso.dyna import Binout
CASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
R13 = os.environ.get('CASE13_RUNS', os.path.join(CASE, '..', 'Case13_Monopile_Dent', 'runs'))
R15 = os.environ.get('S15_RUNS', os.path.join(CASE, 'runs'))
RUNS = [('IMP_BOW_11MJ', R13), ('IMP_BOW_25MJ', R13), ('IMP_BOW_11MJ_C40', R15), ('IMP_BOW_11MJ_C3200', R15),
        ('IMP_BOW_25MJ_C3200', R15)]
PLATE, BACK, GAP = 234664, 155339, 10.0          # plate and back node, same mesh in all runs (see the .k header)
os.makedirs(os.path.join(CASE, 'results_S15'), exist_ok=True)
with open(os.path.join(CASE, 'results_S15', 'S15_curves.csv'), 'w', newline='') as f:
    w = csv.writer(f)
    w.writerow(['run', 'time_s', 'dent_mm', 'contact_force_MN'])
    for job, root in RUNS:
        b = Binout(os.path.join(root, job, 'binout*'))
        t = np.array(b.read('nodout', 'time')); ids = list(b.read('nodout', 'ids'))
        ux = np.array(b.read('nodout', 'x_displacement'))
        dent = -ux[:, ids.index(PLATE)] + ux[:, ids.index(BACK)] - GAP
        F = np.abs(np.array(b.read('rcforc', 'x_force'))); F = F[:, 0] if F.ndim > 1 else F
        Fi = np.interp(t, np.array(b.read('rcforc', 'time')), F) / 1e6
        print('%s: deepest dent %.0f mm at %.2f s, largest force %.1f MN' % (job, dent.max(), t[np.argmax(dent)], Fi.max()))
        for k in range(0, len(t), 2):
            w.writerow([job, '%.4f' % t[k], '%.1f' % dent[k], '%.3f' % Fi[k]])
