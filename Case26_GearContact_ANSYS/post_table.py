# -*- coding: utf-8 -*-
"""Puts the results of all positions of the four jobs in results_summary.csv (needs the ANSYS tables <job>_<k>.csv)."""
import csv, sys
import post_ansys as P, gear_mesh as G
folder, meshdir = (sys.argv[1:] + ['.', '.'])[:2]
rows = []
for job in ('GC_A_norelief', 'GC_B_relief', 'GC_C_fine', 'GC_D_stages'):
    for r in P.table(job, folder, meshdir):
        w = r['T'] * 1000 / G.B / G.RB1
        rows.append(dict(job=job, position_mm=r['g'], torque_Nm=r['T'], share_pair_m1=round(r['F-1'] / w, 4), share_pair_0=round(r['F0'] / w, 4), share_pair_p1=round(r['F1'] / w, 4),
                         pmax_pair_m1_MPa=r['p-1'], pmax_pair_0_MPa=r['p0'], pmax_pair_p1_MPa=r['p1'], root_pinion_MPa=max(r['root1_%d' % t] for t in (-1, 0, 1)), root_wheel_MPa=max(r['root2_%d' % t] for t in (-1, 0, 1)),
                         root_pinion_tooth0_MPa=r['root1_0'], root_wheel_tooth0_MPa=r['root2_0'], pinion_turn_um=round(r['th'] * G.RB1 * 1000, 3), force_check=round(r['sum_w'], 5)))
if rows:
    with open('results_summary.csv', 'w', newline='') as f: w = csv.DictWriter(f, rows[0].keys()); w.writeheader(); w.writerows(rows)
print(len(rows), 'rows')
