"""Case 18 (S19) - dropped object on a horizontal tube (D = 1000 mm, D/t 40 and 80), LS-DYNA quarter model.
Reads runs/<job>/binout* and writes results_S19/S19_results.csv and results_S19/<job>_history.csv.
  dent (main) = |u_x object| - |u_x back node| - 5 mm start gap: how far the object pushes into the tube (the DNV
                definition: load against indentation). back = the opposite side of the tube at mid-length.
  dent_end    = permanent dent after the object bounces off = dent_front at the end of the run.
  dent_front  = |u_x front node| - |u_x back node| (front = top of the tube at the centre of the contact). Under the
                flat BOX the wall at the centre can move further in than the box (it lifts off), so this is a side check.
  force      = 4 x contact force (quarter model); tube energy = 4 x internal energy of the tube parts (matsum 1 and 3)
  DNV        = DNV-RP-C204 (2010) Eq. 3.6 with the same t, f_y, B/D and energy (the dent is written in the .k head)
Run from the case folder: python post/post_S19.py   (numpy, lasso-python)"""
import csv, math, os, re
import numpy as np
from lasso.dyna import Binout

CASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RUNS = os.path.join(CASE, 'runs')
OUT = os.path.join(CASE, 'results_S19')
D, GAP = 1000.0, 5.0


def dnv_force(t, fy, bd, w):
    """DNV-RP-C204 Eq. 3.6 force (N) at dent w (mm)."""
    rc = fy * t * t / 4.0 * math.sqrt(D / t)
    return rc * (22.0 + 1.2 * bd) * (w / D) ** (1.925 / (3.5 + bd))


def read(job):
    head = open(os.path.join(RUNS, job, job + '.k')).read(3000)
    m = re.search(r'D/t (\d+) \(t ([\d.]+), fy ([\d.]+)\), L ([\d.]+) mm; rigid (\w+) ([\d.]+) t at ([\d.]+) m/s \(([\d.]+) MJ\)', head)
    dt, t, fy, L, obj, mass, v0, energy = m.groups()
    dt, t, fy, L, mass, v0, energy = int(dt), float(t), float(fy), float(L), float(mass), float(v0), float(energy)
    onode, back, front = map(int, re.search(r'object node (\d+), back node (\d+), front node (\d+)', head).groups())
    bd = float(re.search(r'B/D ([\d.]+)\): (\d+) mm', head).group(1))
    dnv = float(re.search(r'B/D ([\d.]+)\): (\d+) mm', head).group(2))
    hdrop = float(re.search(r'drop height ([\d.]+) m', head).group(1))
    b = Binout(os.path.join(RUNS, job, 'binout*'))
    nt = np.array(b.read('nodout', 'time'))
    ids = list(b.read('nodout', 'ids'))
    ux = -np.array(b.read('nodout', 'x_displacement'))
    dent = ux[:, ids.index(front)] - ux[:, ids.index(back)]
    dent_obj = ux[:, ids.index(onode)] - ux[:, ids.index(back)] - GAP
    vobj = -np.array(b.read('nodout', 'x_velocity'))[:, ids.index(onode)]
    mids = list(b.read('matsum', 'ids'))
    mie = np.array(b.read('matsum', 'internal_energy'))
    ie_tube = 4.0 * mie[:, [i for i, p in enumerate(mids) if p in (1, 3)]].sum(axis=1)
    rt = np.array(b.read('rcforc', 'time'))
    rf = 4.0 * np.abs(np.array(b.read('rcforc', 'x_force'))[:, 0])
    g = {k: np.array(b.read('glstat', k)) for k in ('time', 'kinetic_energy', 'internal_energy', 'total_energy', 'hourglass_energy')}
    i = int(np.argmax(dent))
    io = int(np.argmax(dent_obj))
    ff = np.interp(nt, rt, rf)
    r = dict(job=job, D_t=dt, t_mm=t, fy_MPa=fy, L_over_D=round(L / D), object=obj, B_over_D=bd, mass_t=mass,
             v0_m_s=v0, drop_height_m=hdrop, energy_MJ=energy, DNV_dent_mm=dnv,
             dent_front_max_mm=round(dent[i], 1), time_dent_max_s=round(nt[i], 4), dent_end_mm=round(dent[-1], 1),
             dent_obj_max_mm=round(dent_obj[io], 1),
             peak_force_MN=round(rf.max() / 1e6, 2), DNV_force_at_DNV_dent_MN=round(dnv_force(t, fy, bd, dnv) / 1e6, 2),
             IE_tube_max_MJ=round(ie_tube.max() / 1e9, 4), IE_tube_end_MJ=round(ie_tube[-1] / 1e9, 4),
             rebound_v_m_s=round(-vobj[-1] / 1000.0, 3),
             energy_balance_end=round(g['total_energy'][-1] / g['total_energy'][0], 4),
             HG_over_IE_end=round(g['hourglass_energy'][-1] / max(g['internal_energy'][-1], 1e-9), 4))
    r['dent_vs_DNV'] = round(r['dent_obj_max_mm'] / dnv, 2)
    r['dent_D_FE'] = round(r['dent_obj_max_mm'] / D, 3)
    r['dent_D_DNV'] = round(dnv / D, 3)
    with open(os.path.join(OUT, job + '_history.csv'), 'w', newline='') as f:
        w = csv.writer(f)
        w.writerow(['time_s', 'dent_mm', 'dent_obj_mm', 'force_MN', 'IE_tube_MJ', 'v_object_m_s'])
        it = np.interp(nt, np.array(b.read('matsum', 'time')), ie_tube)
        for k in range(len(nt)):
            w.writerow([round(nt[k], 5), round(dent[k], 2), round(dent_obj[k], 2), round(ff[k] / 1e6, 4),
                        round(it[k] / 1e9, 5), round(vobj[k] / 1000.0, 4)])
    return r


if __name__ == '__main__':
    os.makedirs(OUT, exist_ok=True)
    jobs = sorted(d for d in os.listdir(RUNS) if d.startswith('DO_') and os.path.isdir(os.path.join(RUNS, d)))
    rows = [read(j) for j in jobs]
    with open(os.path.join(OUT, 'S19_results.csv'), 'w', newline='') as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)
    for r in rows:
        print('%-24s DNV %4.0f  front %6.1f (dent %6.1f) end %6.1f  ratio %.2f  F %5.2f MN  IE %.3f/%.3f MJ  reb %.2f  EB %.3f HG %.3f'
              % (r['job'], r['DNV_dent_mm'], r['dent_front_max_mm'], r['dent_obj_max_mm'], r['dent_end_mm'], r['dent_vs_DNV'],
                 r['peak_force_MN'], r['IE_tube_max_MJ'], r['energy_MJ'], r['rebound_v_m_s'], r['energy_balance_end'], r['HG_over_IE_end']))
