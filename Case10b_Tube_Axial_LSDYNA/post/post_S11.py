"""Case 10b (S11) - the 15 Case 10 axial tubes in LS-DYNA: peak axial force against the Abaqus (Riks) peak and the
EN 1993-1-6:2007 value. Reads runs/<job>/binout* and the Abaqus Case 10 tables copied into abaqus_case10/.
  force      = |y reaction| of the fixed bottom ring (spcforc), divided by the squash load N_pl = 2 pi R t f_y
  shortening = |y displacement| of a top-ring node (nodout)
  static check: kinetic / internal energy (glstat) at the peak
Writes results_S11/S11_results.csv and results_S11/<job>_curve.csv.   Run from the case folder: python post/post_S11.py"""
import csv, os
import numpy as np
from lasso.dyna import Binout

CASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RUNS = os.path.join(CASE, 'runs')
ABQ = os.path.join(CASE, 'abaqus_case10')
OUT = os.path.join(CASE, 'results_S11')
jobs = list(csv.DictReader(open(os.path.join(CASE, 'S11_jobs.csv'))))
abq = {r['job']: r for r in csv.DictReader(open(os.path.join(ABQ, 'dt_results.csv')))}
summ = {int(r['D_over_t']): r for r in csv.DictReader(open(os.path.join(ABQ, 'dt_axial_summary.csv')))}
rows = []
for j in jobs:
    job, dt, kind = j['job'], int(j['D_over_t']), j['kind']
    npl = float(j['N_pl_N'])
    b = Binout(os.path.join(RUNS, job, 'binout*'))
    t = np.array(b.read('spcforc', 'time'))
    N = np.abs(np.array(b.read('spcforc', 'y_resultant'))) / npl
    nt = np.array(b.read('nodout', 'time'))
    ids = list(b.read('nodout', 'ids'))
    top = ids[int(np.argmax(np.abs(np.array(b.read('nodout', 'y_displacement'))[-1])))]
    u = np.interp(t, nt, np.abs(np.array(b.read('nodout', 'y_displacement'))[:, ids.index(top)]))
    gt = np.array(b.read('glstat', 'time'))
    ke = np.interp(t, gt, np.array(b.read('glstat', 'kinetic_energy')))
    ie = np.interp(t, gt, np.array(b.read('glstat', 'internal_energy')))
    hg = np.array(b.read('glstat', 'hourglass_energy'))
    i = int(np.argmax(N))
    a = abq[job]
    s = summ[dt]
    if kind == 'GMNA':
        en = ''
    else:
        en = float(s['EN_' + kind])
    # Abaqus shortening at its peak
    c = list(csv.DictReader(open(os.path.join(ABQ, 'curve_%s.csv' % job))))
    cn = np.array([float(x['N_over_Npl']) for x in c]); cu = np.abs(np.array([float(x['U2_top_mm']) for x in c]))
    k = int(np.argmax(cn))
    r = dict(job=job, D_over_t=dt, kind=kind, t_mm=j['t_mm'], fy_MPa=j['fy_MPa'], d0_mm=j['d0_mm'],
             LSDYNA_Nmax_Npl=round(N[i], 4), LSDYNA_u_at_peak_mm=round(u[i], 1),
             Abaqus_Nmax_Npl=float(a['N_max_over_Npl']), Abaqus_u_at_peak_mm=round(cu[k], 1),
             LSDYNA_vs_Abaqus_pct=round(100 * (N[i] / float(a['N_max_over_Npl']) - 1), 2),
             EN2007_NRk_Npl=en, LSDYNA_over_EN=round(N[i] / en, 3) if en else '',
             KE_over_IE_at_peak=round(ke[i] / ie[i], 4), HG_over_IE_end=round(hg[-1] / ie[-1], 4),
             N_end_over_peak=round(N[-1] / N[i], 3))
    rows.append(r)
    with open(os.path.join(OUT, job + '_curve.csv'), 'w', newline='') as f:
        w = csv.writer(f); w.writerow(['time_s', 'shortening_mm', 'N_over_Npl'])
        for m in range(len(t)):
            w.writerow([round(t[m], 5), round(u[m], 3), round(N[m], 5)])
with open(os.path.join(OUT, 'S11_results.csv'), 'w', newline='') as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
for r in rows:
    print('%-14s LS %.4f (u %5.1f)  ABQ %.4f (u %5.1f)  diff %+5.2f %%  EN %s  LS/EN %s  KE/IE %.4f HG %.4f end/peak %.3f' % (
        r['job'], r['LSDYNA_Nmax_Npl'], r['LSDYNA_u_at_peak_mm'], r['Abaqus_Nmax_Npl'], r['Abaqus_u_at_peak_mm'],
        r['LSDYNA_vs_Abaqus_pct'], r['EN2007_NRk_Npl'], r['LSDYNA_over_EN'], r['KE_over_IE_at_peak'], r['HG_over_IE_end'], r['N_end_over_peak']))
