"""Case 17 (S18) - ship impact on the IEA 15 MW monopile with a deformable bow.
Reads runs/<job>/binout* and writes results_S18/S18_results.csv and results_S18/<job>_history.csv.
  dent       = |u_x front node| - |u_x back node| of the monopile at the impact height (front = where the stem hits)
  bow crush  = |u_x bulkhead node| - |u_x stem node| (how much the bow gets shorter)
  energy split from matsum: internal energy of the monopile parts (101-109, 2xx), the bow (401-403), the tower (3xx)
Run from the case folder: python post/post_S18.py   (numpy, lasso-python)"""
import csv, math, os, re
import numpy as np
from lasso.dyna import Binout

CASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RUNS = os.path.join(CASE, 'runs')
JOBS = ['BOW_RIGID_11MJ', 'BOW_SOFT_11MJ', 'BOW_STRONG_11MJ', 'BOW_SOFT_25MJ', 'BOW_STRONG_25MJ']
CASE13 = {11.0: 1006.0, 24.75: 1486.0}      # Case 13 step 2, rigid flat plate B = 0.5 D (results_S10s2)


def read(job):
    head = open(os.path.join(RUNS, job, job + '.k')).read(2000)
    back, front, stem, bulk = map(int, re.search(r'back node (\d+), front node (\d+), stem node (\d+), bulkhead node (\d+)', head).groups())
    energy = float(re.search(r'\(([\d.]+) MJ\)', head).group(1))
    dnv = float(re.search(r'energy in the monopile\): (\d+) mm', head).group(1))
    b = Binout(os.path.join(RUNS, job, 'binout*'))
    nt = np.array(b.read('nodout', 'time'))
    ids = list(b.read('nodout', 'ids'))
    ux = -np.array(b.read('nodout', 'x_displacement'))
    dent = ux[:, ids.index(front)] - ux[:, ids.index(back)]
    crush = ux[:, ids.index(bulk)] - ux[:, ids.index(stem)]
    ship = ux[:, ids.index(bulk)]
    mt = np.array(b.read('matsum', 'time'))
    mids = list(b.read('matsum', 'ids'))
    mie = np.array(b.read('matsum', 'internal_energy'))
    pick = lambda f: mie[:, [i for i, p in enumerate(mids) if f(p)]].sum(axis=1)
    ie_mp = pick(lambda p: 100 < p < 300)
    ie_bow = pick(lambda p: 400 < p < 500)
    ie_tw = pick(lambda p: 300 < p < 400)
    rt = np.array(b.read('rcforc', 'time'))
    rf = np.abs(np.array(b.read('rcforc', 'x_force'))[:, 0])
    g = {k: np.array(b.read('glstat', k)) for k in ('time', 'kinetic_energy', 'internal_energy', 'total_energy',
                                                    'hourglass_energy', 'added_mass', 'sliding_interface_energy')}
    i = int(np.argmax(dent))
    tmax = nt[i]
    j = int(np.argmax(ie_mp + ie_bow + ie_tw))
    e_tot = (ie_mp + ie_bow + ie_tw)[j]
    istop = int(np.argmax(ship))
    r = dict(job=job, bow=job.split('_')[1], energy_MJ=energy, DNV_dent_mm=dnv,
             case13_rigid_plate_dent_mm=CASE13.get(energy, float('nan')),
             dent_max_mm=round(dent[i]), time_dent_max_s=round(tmax, 3), dent_end_mm=round(dent[-1]),
             bow_crush_max_mm=round(crush.max()), bow_crush_end_mm=round(crush[-1]),
             peak_force_MN=round(rf.max() / 1e6, 1), ship_stops_s=round(nt[istop], 3),
             IE_monopile_MJ=round(ie_mp[j] / 1e9, 2), IE_bow_MJ=round(ie_bow[j] / 1e9, 2), IE_tower_MJ=round(ie_tw[j] / 1e9, 3),
             bow_share_pct=round(100 * ie_bow[j] / e_tot, 1), monopile_share_pct=round(100 * ie_mp[j] / e_tot, 1),
             energy_balance_end=round(g['total_energy'][-1] / g['total_energy'][0], 4),
             HG_over_IE_end=round(g['hourglass_energy'][-1] / g['internal_energy'][-1], 4),
             added_mass_t=round(g['added_mass'][-1], 2) if len(g['added_mass']) else 0.0)
    r['dent_vs_DNV'] = round(r['dent_max_mm'] / dnv, 2)
    r['dent_vs_case13'] = round(r['dent_max_mm'] / r['case13_rigid_plate_dent_mm'], 2)
    os.makedirs(os.path.join(CASE, 'results_S18'), exist_ok=True)
    with open(os.path.join(CASE, 'results_S18', job + '_history.csv'), 'w', newline='') as f:
        w = csv.writer(f)
        w.writerow(['time_s', 'dent_mm', 'bow_crush_mm', 'ship_move_mm', 'contact_force_MN', 'IE_monopile_MJ', 'IE_bow_MJ'])
        for k in range(0, len(nt), 5):
            w.writerow([round(nt[k], 4), round(dent[k], 1), round(crush[k], 1), round(ship[k], 1),
                        round(np.interp(nt[k], rt, rf) / 1e6, 3), round(np.interp(nt[k], mt, ie_mp) / 1e9, 4),
                        round(np.interp(nt[k], mt, ie_bow) / 1e9, 4)])
    return r


rows = [read(j) for j in JOBS]
with open(os.path.join(CASE, 'results_S18', 'S18_results.csv'), 'w', newline='') as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0]))
    w.writeheader()
    w.writerows(rows)
for r in rows:
    print(r)
