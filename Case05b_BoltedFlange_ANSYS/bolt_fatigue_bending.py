# -*- coding: utf-8 -*-
"""Bolt force and bolt fatigue life from the ANSYS solid-bolt runs, without and with the bolt bending.
Reads results_ansys/*_RESULT.txt (ANSYS) and the Case 05 Abaqus curves. Writes bolt_force_compare.csv, bolt_fatigue_bending.csv.
Stress range for wall force cycles 0 -> Z -> 0:  dF/A_s  (axial)  and  dF/A_s + dM/W_s  (axial + bending, wall side of the bolt).
A_s = 2676 mm2 (M64), W_s = pi d_s^3/32 with d_s = sqrt(4 A_s/pi). S-N curve: EN 1993-1-9 detail 50 with size factor, as in Case 05."""
import csv, math, os
AS = 2676.0; DS = math.sqrt(4 * AS / math.pi); WS = math.pi * DS ** 3 / 32
KS = (30 / 64.) ** .25; SC = 50 * KS; SD = .737 * SC; SL = .549 * SD


def life(s):
    return math.inf if s <= SL else 2e6 * (SC / s) ** 3 if s >= SD else 5e6 * (SD / s) ** 5


def ansys(run):
    """rows: Z, bolt force, moment mid, upper, lower (kN, kNm); the first two rows are the preload"""
    L = [l for l in open('results_ansys/%s_RESULT.txt' % run) if l.count(',') == 7 and 'Z kN' not in l]
    return [[float(v) for v in l.split(',')] for l in L][1:]


def abaqus(run):
    R = {float(r['Z_kN']): float(r['bolt_force_kN_SF1']) for r in csv.DictReader(open('results_abaqus/flange_curve_%s.csv' % run))}
    M = {float(r['Z_kN']): -float(r['SM2_kNm']) for r in csv.DictReader(open('results_abaqus/flange_curve_%s.csv' % run))}
    return sorted(R.items()), sorted(M.items())


def at(p, z):
    for a, b in zip(p, p[1:]):
        if a[0] - 1e-9 <= z <= b[0] + 1e-9:
            return a[1] + (b[1] - a[1]) * (z - a[0]) / (b[0] - a[0])


RUNS = [('FL_A_tension', 'FL_TENSION', 'no gap'), ('FL_D_tension_gap2', 'FL_GAP_OUT_2', '2 mm gap')]


def table():
    out = []
    for run, ab, name in RUNS:
        R = ansys(run); F0, M0 = R[0][1], R[0][4]
        for r in R[1:]:
            ax = (r[1] - F0) * 1e3 / AS; be = abs(r[4] - M0) * 1e6 / WS          # moment on the nut side
            out.append(dict(case=name, Z_kN=r[0], axial_MPa=ax, bending_MPa=be, total_MPa=ax + be, N_axial=life(ax), N_with_bending=life(ax + be)))
    return out


def cutoff(pts):                                    # wall force where the stress range reaches the cut-off limit
    for a, b in zip(pts, pts[1:]):
        if a[1] <= SL <= b[1]:
            return a[0] + (b[0] - a[0]) * (SL - a[1]) / (b[1] - a[1])


if __name__ == '__main__':
    with open('bolt_force_compare.csv', 'w') as f:
        f.write('case,Z_kN,ansys_solid_bolt_kN,abaqus_beam_bolt_kN,difference_pct,ansys_moment_mid_kNm,abaqus_moment_mid_kNm\n')
        for run, ab, name in RUNS + [('FL_B_compression', 'FL_COMPRESSION', 'no gap')]:
            F, M = abaqus(ab)
            for r in ansys(run):
                q = at(F, r[0]); f.write('%s,%g,%.1f,%.1f,%.2f,%.3f,%.3f\n' % (name, r[0], r[1], q, 100 * (r[1] / q - 1), r[2], at(M, r[0])))
    T = table()
    with open('bolt_fatigue_bending.csv', 'w') as f:
        f.write(','.join(T[0]) + '\n')
        for t in T:
            f.write(','.join(v if isinstance(v, str) else '%.4g' % v for v in t.values()) + '\n')
    print(open('bolt_force_compare.csv').read()); print(open('bolt_fatigue_bending.csv').read())
    for name in ('no gap', '2 mm gap'):
        for k in ('axial_MPa', 'total_MPa'):
            print(name, k, 'cut-off (%.1f MPa) at Z = %.0f kN' % (SL, cutoff([(0, 0)] + [(t['Z_kN'], t[k]) for t in T if t['case'] == name])))
