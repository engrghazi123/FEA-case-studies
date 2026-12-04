"""Case 12b (S16): mean and peak crushing force of the top-trigger runs, compared with the tests and with S9c.
Run from the case folder:  python post/post_S16.py  (needs numpy, lasso-python; reads ../Case12_Tube_Crush/results_S9c)."""
import csv, os
import numpy as np
from lasso.dyna import Binout
CASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
S9C = os.path.join(CASE, '..', 'Case12_Tube_Crush', 'results_S9c', 'S9c_results.csv')
rows = []
for r in csv.DictReader(open(S9C)):
    s = r['tube']; job = s + '_HD_R2CT'
    b = Binout(os.path.join(CASE, 'runs', job, 'binout*'))
    t = np.array(b.read('spcforc', 'time')); F = np.abs(np.array(b.read('spcforc', 'z_resultant'))) / 1000.0
    d = np.where(t < 0.01, 1000.0 * t * t / 0.02, 1000.0 * (t - 0.005))      # plate travel, mm (same ramp as Case 12)
    E = np.concatenate([[0.0], np.cumsum(0.5 * (F[1:] + F[:-1]) * np.diff(d))])
    de = min(295.0, d[-1]); pm = np.interp(de, d, E) / de
    g = {k: np.array(b.read('glstat', k)) for k in ('time', 'internal_energy', 'kinetic_energy', 'hourglass_energy',
                                                     'energy_ratio', 'sliding_interface_energy')}
    m = g['time'] > 0.02
    pt, pu = float(r['test_Pm_kN']), float(r['test_Pu_kN'])
    rows.append(dict(tube=s, test_Pm_kN=pt, S9c_Pm=float(r['R2C_Pm']), S16_Pm=round(pm, 1),
                     S16_vs_test_pct=round(100 * (pm / pt - 1), 1), S16_vs_S9c_pct=round(100 * (pm / float(r['R2C_Pm']) - 1), 1),
                     test_Pu_kN=pu, S9c_Pu=float(r['R2C_Pu']), S16_Pu=round(F.max(), 1), S16_Pu_vs_test_pct=round(100 * (F.max() / pu - 1), 1),
                     KE_IE_max=round((g['kinetic_energy'][m] / g['internal_energy'][m]).max(), 4),
                     energy_ratio='%.3f-%.3f' % (g['energy_ratio'][m].min(), g['energy_ratio'][m].max()),
                     sliding_energy_min_pct_IE=round(100 * (g['sliding_interface_energy'][m] / g['internal_energy'][m]).min(), 1)))
with open(os.path.join(CASE, 'results_S16', 'S16_results.csv'), 'w', newline='') as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
for x in rows: print(x)
