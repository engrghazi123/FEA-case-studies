"""Case 12c (S17): mean and peak crushing force with the steel curve 'HX' (hardening continued after the tensile
strength), compared with the tests and with Case 12b (S16, same model, curve flat after the tensile strength).
US5 and US6 were not run, and US1 / US2 were stopped at 240 / 252 mm of crushing (the server was taken over by another
user's job), so the mean force is given twice: up to 295 mm where the run got there (as Case 12b), and up to the
same 235 mm for every run and for S16 (a fair like-for-like comparison).
Run from the case folder:  python post/post_S17.py   (numpy, lasso-python; reads ../Case12b_Tube_Crush_Trigger)."""
import csv, os
import numpy as np
from lasso.dyna import Binout

CASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
S16 = os.path.join(CASE, '..', 'Case12b_Tube_Crush_Trigger')
D_FULL, D_COMMON = 295.0, 235.0


def curve(run_dir):
    b = Binout(os.path.join(run_dir, 'binout*'))
    t = np.array(b.read('spcforc', 'time'))
    F = np.abs(np.array(b.read('spcforc', 'z_resultant'))) / 1000.0
    d = np.where(t < 0.01, 1000.0 * t * t / 0.02, 1000.0 * (t - 0.005))      # plate travel, mm (same ramp as Case 12)
    E = np.concatenate([[0.0], np.cumsum(0.5 * (F[1:] + F[:-1]) * np.diff(d))])
    g = {k: np.array(b.read('glstat', k)) for k in ('time', 'internal_energy', 'kinetic_energy', 'energy_ratio',
                                                     'hourglass_energy')}
    return d, F, E, g


def pm(d, E, upto):
    return np.interp(upto, d, E) / upto if d[-1] >= upto - 0.5 else float('nan')


rows = []
for r in csv.DictReader(open(os.path.join(S16, 'results_S16', 'S16_results.csv'))):
    s = r['tube']
    job = s + '_HX_R2CT'
    if not os.path.exists(os.path.join(CASE, 'runs', job, 'binout0000')):
        print(s, 'not run'); continue
    d, F, E, g = curve(os.path.join(CASE, 'runs', job))
    d6, F6, E6, _ = curve(os.path.join(S16, 'runs', s + '_HD_R2CT'))
    pt, pu = float(r['test_Pm_kN']), float(r['test_Pu_kN'])
    m = g['time'] > 0.02
    p_full, p_c, p6_c = pm(d, E, D_FULL), pm(d, E, D_COMMON), pm(d6, E6, D_COMMON)
    rows.append(dict(tube=s, crush_reached_mm=round(d[-1], 1), test_Pm_kN=pt,
                     S16_Pm_295=float(r['S16_Pm']), S17_Pm_295=round(p_full, 1) if p_full == p_full else '',
                     S17_vs_test_295_pct=round(100 * (p_full / pt - 1), 1) if p_full == p_full else '',
                     S16_Pm_235=round(p6_c, 1), S17_Pm_235=round(p_c, 1),
                     S17_vs_S16_235_pct=round(100 * (p_c / p6_c - 1), 1), S17_vs_test_235_pct=round(100 * (p_c / pt - 1), 1),
                     test_Pu_kN=pu, S16_Pu=float(r['S16_Pu']), S17_Pu=round(F.max(), 1),
                     S17_Pu_vs_test_pct=round(100 * (F.max() / pu - 1), 1),
                     KE_IE_max=round((g['kinetic_energy'][m] / g['internal_energy'][m]).max(), 4),
                     HG_IE_end=round(g['hourglass_energy'][-1] / g['internal_energy'][-1], 4),
                     energy_ratio='%.3f-%.3f' % (g['energy_ratio'][m].min(), g['energy_ratio'][m].max())))
    with open(os.path.join(CASE, 'results_S17', job + '_force.csv'), 'w', newline='') as f:
        w = csv.writer(f); w.writerow(['crush_mm', 'force_kN'])
        for k in range(0, len(d), max(1, len(d) // 1500)):
            w.writerow([round(d[k], 2), round(F[k], 2)])
with open(os.path.join(CASE, 'results_S17', 'S17_results.csv'), 'w', newline='') as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
for x in rows: print(x)
