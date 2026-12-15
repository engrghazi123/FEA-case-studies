# -*- coding: utf-8 -*-
"""
L22 - Case 03: fatigue check of the tower door and the girth welds to DNV-RP-C203 (plain Python: numpy, scipy).
Reads the stress tables of iea15mw_L22_fatigue.py (results_L22) and writes fatigue_L22.csv, girth_welds_L22.csv,
door_edge_<job>.csv and fatigue_summary_L22.txt into the output folder.

Usage:  python post_L22_fatigue.py <results_L22 folder> <output folder>

Rules used (DNVGL-RP-0005:2014-06 = DNV-RP-C203, pages read as images):
  S-N curves in air, Table 2-1: C: log a1 12.592, m1 3, k 0.05, 73.10 MPa at 1e7; B2: log a1 14.885, m1 4, k 0;
      D: log a1 12.164, m1 3, k 0.20, 52.63 MPa at 1e7 (m2 = 5 beyond 1e7).
  Thickness effect eq. (2.4.3): stress x (t/t_ref)^k, t_ref = 25 mm, t = t_ref if t < t_ref;
      butt welds: t -> t_eff = min(14 + 0.66 Lt, T), eq. (2.4.4).
  Girth welds with a thickness step, eq. (3.3.5): SCF = 1 + 6 (dt + dm - d0)/t * 1/(1 + (T/t)^b) * exp(-a),
      a = 1.82 L / sqrt(D t) * 1/(1 + (T/t)^b), b = 1.5 - 1/log(D/t) + 3/log(D/t)^2, d0 = 0.1 t (inside the S-N curve).
  Hot-spot stress, method A (shell model, no weld): linear extrapolation from 0.5t and 1.5t to the intersection line,
      eq. (4.3.1): s_eff = max( sqrt(s_perp^2 + 0.81 tau^2), alpha |s1|, alpha |s2| ), alpha = 0.90 (C2: manual weld,
      stress parallel to the weld, Table A-3); hot-spot S-N curve D (4.3.5).
  Free cut edge (no weld): Table A-1, C (manual gas cut) or B2 (machine gas cut); the stress includes the SCF of the hole.
Result per detail: the largest damage-equivalent BASE-moment range at 1e7 cycles (constant amplitude) that the detail
can carry with a fatigue design factor DFF = 1: dM_allow = s_1e7 / (thickness factor x stress per MNm).
"""
from __future__ import print_function
import csv
import math
import os
import sys

import numpy as np
from scipy.interpolate import LinearNDInterpolator

RES = sys.argv[1] if len(sys.argv) > 1 else 'results_L22'
OUT = sys.argv[2] if len(sys.argv) > 2 else os.path.join(RES, 'fatigue')
if not os.path.isdir(OUT):
    os.makedirs(OUT)

# ---------------- model data (same as iea15mw_L22_fatigue.py) ----------------
DOOR_W, DOOR_H, DOOR_YC = 1300.0, 2600.0, 3500.0
W2, HS = DOOR_W / 2.0, DOOR_H / 2.0 - DOOR_W / 2.0
T_DOOR = 39.496                     # wall thickness of section S01 (door section), mm
M_REF = 415.0                       # MNm, base moment of the runs (checked with the base reactions)

# ---------------- DNV-RP-C203 data (Table 2-1) ----------------
SN = {   # name: (m1, log a1, m2, log a2, k, stress range at 1e7 cycles)
    'B2': (4.0, 14.885, 5.0, 16.856, 0.00, 93.59),
    'C': (3.0, 12.592, 5.0, 16.320, 0.05, 73.10),
    'D': (3.0, 12.164, 5.0, 15.606, 0.20, 52.63),
    'E': (3.0, 12.010, 5.0, 15.350, 0.20, 46.78),
}
T_REF = 25.0
ALPHA_C2 = 0.90


def thick_factor(curve, t):
    k = SN[curve][4]
    return (max(t, T_REF) / T_REF) ** k


def check_curves():
    """The 1e7 values must follow from log a1 and m1 (protects against a typing error in the table above)."""
    for c, (m1, la1, m2, la2, k, s7) in SN.items():
        s = 10 ** ((la1 - 7.0) / m1)
        s2 = 10 ** ((la2 - 7.0) / m2)
        assert abs(s / s7 - 1) < 0.002 and abs(s2 / s7 - 1) < 0.002, (c, s, s2, s7)


check_curves()


def read_rows(path):
    with open(path) as f:
        return list(csv.DictReader(f))


def load_door(job):
    rows = read_rows(os.path.join(RES, 'fat_door_%s.csv' % job))
    d = {}
    for r in rows:
        sp = int(r['sp'])
        d.setdefault(sp, []).append([float(r['x_mm']), float(r['y_mm']), float(r['z_mm']),
                                     float(r['S11_hoop_MPa']), float(r['S22_axial_MPa']), float(r['S12_MPa'])])
    return dict((sp, np.array(v)) for sp, v in d.items())


def stadium(zq, yq):
    """distance from the door outline (>0 outside = in the steel) and outward unit normal (into the steel), (z, y)."""
    dy = yq - DOOR_YC
    if abs(dy) <= HS:
        dist = abs(zq) - W2
        n = (math.copysign(1.0, zq), 0.0)
    else:
        cy = DOOR_YC + math.copysign(HS, dy)
        rz, ry = zq, yq - cy
        rr = math.hypot(rz, ry)
        dist = rr - W2
        n = (rz / rr, ry / rr)
    return dist, n


def principal(szz, syy, szy):
    c = 0.5 * (szz + syy)
    r = math.sqrt((0.5 * (szz - syy)) ** 2 + szy ** 2)
    return c + r, c - r


def edge_frame(szz, syy, szy, n):
    """stress components normal / parallel to the edge (n = normal into the steel, tangent = edge direction)."""
    nz, ny = n
    tz, ty = -ny, nz
    s_perp = szz * nz * nz + syy * ny * ny + 2 * szy * nz * ny
    s_par = szz * tz * tz + syy * ty * ty + 2 * szy * tz * ty
    tau = (szz * nz * tz + syy * ny * ty + szy * (nz * ty + ny * tz))
    return s_perp, s_par, tau


def shear_sign(data):
    """Shell local axes here: S11 = hoop, S22 = axial; the sign of S12 in the (z, y) frame depends on the element
    normal. Choose the sign for which the traction on the free door edge (bare door) is smallest."""
    best = None
    for sg in (+1.0, -1.0):
        tot = 0.0
        for sp, a in data.items():
            for x, y, z, s11, s22, s12 in a:
                dist, n = stadium(z, y)
                if abs(dist) < 1.0 and abs(y - DOOR_YC) > HS + 100.0:      # arcs only (inclined edge)
                    sp_, spar, tau = edge_frame(s11, s22, sg * s12, n)
                    tot += sp_ ** 2 + tau ** 2
        print('    shear sign %+d: sum of squared edge tractions on the arcs %.4g' % (sg, tot))
        if best is None or tot < best[1]:
            best = (sg, tot)
    return best[0]


def edge_nodes(a):
    out = []
    for i, (x, y, z, s11, s22, s12) in enumerate(a):
        dist, n = stadium(z, y)
        if abs(dist) < 1.0:
            out.append(i)
    return out


def edge_position(z, y):
    """position along the outline, 0..360 deg: 0 = +z side middle, 90 = top, 180 = -z side, 270 = bottom."""
    return math.degrees(math.atan2((y - DOOR_YC) / (DOOR_H / 2.0), z / W2)) % 360.0


def analyse_door(job, sg):
    data = load_door(job)
    rows = []
    for sp, a in sorted(data.items()):
        pts = a[:, [2, 1]]                                   # (z, y)
        interp = LinearNDInterpolator(pts, a[:, 3:6])
        for i in edge_nodes(a):
            x, y, z, s11, s22, s12 = a[i]
            dist, n = stadium(z, y)
            s1, s2 = principal(s11, s22, sg * s12)
            edge = s1 if abs(s1) >= abs(s2) else s2           # free edge: the tangential stress (largest principal)
            # hot-spot read-out points 0.5 t and 1.5 t from the edge, into the steel
            q = []
            for f in (0.5, 1.5):
                d = f * T_DOOR
                q.append(interp(np.array([[z + n[0] * d, y + n[1] * d]]))[0])
            if np.any(np.isnan(q)):
                continue
            comp = []
            for (a11, a22, a12) in q:
                comp.append(edge_frame(a11, a22, sg * a12, n))
            hs = [1.5 * comp[0][j] - 0.5 * comp[1][j] for j in range(3)]     # linear extrapolation to the edge
            s_perp, s_par, tau = hs
            h1, h2 = principal_edge(s_perp, s_par, tau)
            s_eff = max(math.sqrt(s_perp ** 2 + 0.81 * tau ** 2), ALPHA_C2 * abs(h1), ALPHA_C2 * abs(h2))
            rows.append({'job': job, 'sp': sp, 'z_mm': z, 'y_mm': y, 'pos_deg': edge_position(z, y),
                         'edge_stress_MPa': edge, 'hs_perp_MPa': s_perp, 'hs_par_MPa': s_par, 'hs_tau_MPa': tau,
                         'hs_eff_MPa': s_eff, 's_0p5t_par_MPa': comp[0][1], 's_1p5t_par_MPa': comp[1][1]})
    return rows


def principal_edge(s_perp, s_par, tau):
    """eq. (4.3.2) and (4.3.3)"""
    c = 0.5 * (s_perp + s_par)
    r = 0.5 * math.sqrt((s_perp - s_par) ** 2 + 4 * tau ** 2)
    return c + r, c - r


def write_csv(path, rows, cols):
    with open(path, 'w', newline='') as f:
        w = csv.writer(f)
        w.writerow(cols)
        for r in rows:
            w.writerow([('%.4f' % r[c]) if isinstance(r[c], float) else r[c] for c in cols])


# ---------------- nominal stress and girth welds (NODOOR_FAT) ----------------
def read_geometry():
    rows = []
    with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'data', 'iea15mw_tower_geometry.csv')) as f:
        for line in f:
            line = line.strip()
            if not line or line.startswith('#') or line.lower().startswith('z'):
                continue
            z, d, t = [float(v) for v in line.split(',')[:3]]
            rows.append((z * 1000.0, d * 1000.0, t))
    secs = []
    for r in rows:
        if secs and abs(secs[-1][-1][2] - r[2]) < 1e-9:
            secs[-1].append(r)
        else:
            secs.append([r])
    out = []
    for k, g in enumerate(secs):
        z0 = out[-1][2] if out else g[0][0]
        out.append(('S%02d' % (k + 1), z0, g[-1][0], g[0][1], g[-1][1], g[0][2]))
    return out


def mer_points(secs):
    pts = []
    for k, (nm, z0, z1, d0, d1, t) in enumerate(secs):
        if k == 0:
            pts.append((d0 / 2.0 - t / 2.0, 0.0))
        t_above = secs[k + 1][5] if k < len(secs) - 1 else t
        pts.append((d1 / 2.0 - (t + t_above) / 4.0, z1 - secs[0][1]))
    return pts


def mid_geom(secs, y):
    pts = mer_points(secs)
    for k in range(len(secs)):
        yb, yt = pts[k][1], pts[k + 1][1]
        if yb - 1e-6 <= y <= yt + 1e-6:
            s = (y - yb) / (yt - yb)
            return pts[k][0] + s * (pts[k + 1][0] - pts[k][0]), secs[k][5]
    raise ValueError(y)


def hand_moment(secs, F=2.8e6, m_base=415.0e9):
    """Beam theory, same load as the FE runs: top force F + uniform wind traction giving the base moment m_base."""
    H = secs[-1][2] - secs[0][1]
    n = 4000
    dy = H / n
    integ = sum(2 * math.pi * mid_geom(secs, (i + 0.5) * dy)[0] * (i + 0.5) * dy * dy for i in range(n))
    tr = (m_base - F * H) / integ

    def m_at(y):
        k = 800
        d = (H - y) / k
        return F * (H - y) + sum(tr * 2 * math.pi * mid_geom(secs, y + (i + 0.5) * d)[0] * d * ((i + 0.5) * d)
                                 for i in range(k))
    return m_at


def girth_welds(dm_extra=0.0, lt_factor=1.0):
    secs = read_geometry()
    zb = secs[0][1]
    strip = read_rows(os.path.join(RES, 'fat_strip_NODOOR_FAT.csv'))
    # On the cones (sections S03-S10) the default shell axes are NOT hoop/axial and they differ between the elements
    # around a node, so single components cannot be averaged. S11 + S22 (in-plane trace) does not depend on the axes;
    # on the +x line under bending the hoop stress is about 0, so the trace = the axial stress.
    by_y = {}
    for r in strip:
        by_y.setdefault(round(float(r['y_mm']), 3), []).append(float(r['S11_hoop_MPa']) + float(r['S22_axial_MPa']))
    ys = np.array(sorted(by_y))
    mem = np.array([np.mean(by_y[y]) for y in ys])            # membrane = mean of the two surfaces
    hand_m = hand_moment(secs)
    rows = []
    for k in range(len(secs) - 1):
        nb, z0b, z1b, d0b, d1b, tb = secs[k]
        na, z0a, z1a, d0a, d1a, ta = secs[k + 1]
        yw = z1b - zb
        D = 0.5 * (d1b + d0a)
        t, T = min(tb, ta), max(tb, ta)
        side = +1.0 if ta <= tb else -1.0                     # thinner plate above (+1) or below (-1)
        sel = (side * (ys - yw) > 150.0) & (side * (ys - yw) < 600.0)     # 150-600 mm into the thinner plate
        s_nom = float(np.mean(np.abs(mem[sel])))
        r_mid = D / 2.0 - t / 2.0
        y_read = yw + side * 375.0
        r_h, t_h = mid_geom(secs, y_read)
        s_hand = hand_m(y_read) / (math.pi * r_h ** 2 * t_h)
        L = lt_factor * t                                     # weld width at the surface (assumed = thinner plate)
        dt = 0.5 * (T - t)                                    # one side flush (DNV Fig. 3-9 b)
        d0 = 0.1 * t
        dm = d0 + dm_extra                                    # misalignment; base case = what the S-N curve includes
        if T / t > 2.0:
            raise ValueError('T/t > 2: eq. 3.3.5 not valid')
        lg = math.log10(D / t)
        beta = 1.5 - 1.0 / lg + 3.0 / lg ** 2
        fac = 1.0 / (1.0 + (T / t) ** beta)
        alpha = 1.82 * L / math.sqrt(D * t) * fac
        scf = 1.0 + 6.0 * (dt + dm - d0) / t * fac * math.exp(-alpha)
        t_eff = min(14.0 + 0.66 * L, t)
        tf = thick_factor('D', t_eff)
        s_use = max(s_nom, s_hand)                             # conservative: the larger of FE and hand value
        hs = s_use * scf / M_REF                               # MPa per MNm of base moment
        rows.append({'weld': '%s/%s' % (nb, na), 'z_m': z1b / 1000.0, 'y_mm': yw, 'D_mm': D, 't_mm': t, 'T_mm': T,
                     'nominal_FE_MPa_at_415MNm': s_nom, 'nominal_hand_MPa': s_hand,
                     'FE_vs_hand_pct': 100.0 * (s_nom / s_hand - 1.0), 'SCF_eq3.3.5': scf, 't_eff_mm': t_eff,
                     'thickness_factor': tf, 'hot_spot_MPa_per_MNm': hs,
                     'dM_allow_1e7_MNm': SN['D'][5] / (tf * hs), 'r_mid_mm': r_mid})
    return rows


# ---------------- main ----------------
def main():
    lines = []

    def say(s=''):
        print(s)
        lines.append(s)

    say('L22 fatigue check (DNV-RP-C203), stresses at base moment %.0f MNm, results per MNm of moment range' % M_REF)
    # nominal axial membrane stress at the door height (no door)
    strip = read_rows(os.path.join(RES, 'fat_strip_NODOOR_FAT.csv'))
    near = {}
    for r in strip:
        near.setdefault(float(r['y_mm']), []).append(float(r['S22_axial_MPa']))
    y0 = min(near, key=lambda y: abs(y - DOOR_YC))
    s_nom_door = abs(np.mean(near[y0]))
    say('Nominal axial stress at the door height (no door, y = %.0f mm): %.2f MPa = %.4f MPa/MNm'
        % (y0, s_nom_door, s_nom_door / M_REF))

    # shear sign from the bare door
    sg = shear_sign(load_door('DOOR_FAT_fine4'))
    say('Sign of S12 in the (hoop, axial) frame chosen from the free-edge traction check: %+d' % sg)

    jobs = ['DOOR_FAT_fine', 'DOOR_FAT_fine4', 'DOORFR_FAT_fine', 'DOORFR_FAT_fine4', 'DOOR_FAT_fine4_Z',
            'DOORFR_FAT_fine4_Z']
    res = []
    cols = ['job', 'sp', 'z_mm', 'y_mm', 'pos_deg', 'edge_stress_MPa', 'hs_perp_MPa', 'hs_par_MPa', 'hs_tau_MPa',
            'hs_eff_MPa', 's_0p5t_par_MPa', 's_1p5t_par_MPa']
    peaks = {}
    for job in jobs:
        rows = analyse_door(job, sg)
        write_csv(os.path.join(OUT, 'door_edge_%s.csv' % job), rows, cols)
        e = max(rows, key=lambda r: abs(r['edge_stress_MPa']))
        h = max(rows, key=lambda r: r['hs_eff_MPa'])
        # free-edge check: traction normal to the edge should be small compared with the edge stress
        resid = max(abs(r['hs_perp_MPa']) for r in rows)
        peaks[job] = (e, h)
        say('%-20s %4d edge points | edge stress max %7.1f MPa (SCF %.2f) at pos %5.1f deg, y %6.0f, z %5.0f, surface %d'
            ' | hot spot s_eff max %7.1f MPa at pos %5.1f deg, y %6.0f, z %5.0f, surface %d'
            % (job, len(rows) // 2, abs(e['edge_stress_MPa']), abs(e['edge_stress_MPa']) / s_nom_door,
               e['pos_deg'], e['y_mm'], e['z_mm'], e['sp'], h['hs_eff_MPa'], h['pos_deg'], h['y_mm'], h['z_mm'],
               h['sp']))

    # ----- fatigue: allowable damage-equivalent base-moment range at 1e7 cycles -----
    out = []

    def add(detail, job, stress, curve, t, note):
        tf = thick_factor(curve, t)
        per = stress / M_REF
        dm = SN[curve][5] / (tf * per)
        out.append({'detail': detail, 'job': job, 'stress_at_415MNm_MPa': stress, 'MPa_per_MNm': per,
                    'SN_curve': curve, 'thickness_factor': tf, 'allowed_stress_range_1e7_MPa': SN[curve][5] / tf,
                    'dM_allow_base_1e7_MNm': dm, 'note': note})

    for job in jobs:
        e, h = peaks[job]
        wind = 'wind 90 deg' if job.endswith('_Z') else 'wind on the door side'
        if job.startswith('DOORFR'):
            add('Door frame weld, hot spot (method A, alpha 0.90)', job, h['hs_eff_MPa'], 'D', T_DOOR, wind)
        else:
            add('Bare door, cut edge, manual gas cut', job, abs(e['edge_stress_MPa']), 'C', T_DOOR, wind)
            add('Bare door, cut edge, machine gas cut', job, abs(e['edge_stress_MPa']), 'B2', T_DOOR, wind)
    girth = girth_welds()
    write_csv(os.path.join(OUT, 'girth_welds_L22.csv'), girth,
              ['weld', 'z_m', 'D_mm', 't_mm', 'T_mm', 'nominal_FE_MPa_at_415MNm', 'nominal_hand_MPa', 'FE_vs_hand_pct', 'SCF_eq3.3.5', 't_eff_mm',
               'thickness_factor', 'hot_spot_MPa_per_MNm', 'dM_allow_1e7_MNm'])
    say('')
    say('Girth welds (nominal from NODOOR_FAT, SCF eq. 3.3.5 with misalignment = the 0.1 t inside the curve, L = t, curve D):')
    say('  (nominal = axial membrane stress 150-600 mm into the thinner plate; hand = M(y) / (pi r^2 t) at 375 mm)')
    secs = read_geometry()
    for g in girth:
        # hand check of the nominal stress: beam theory with the FE base moment shape
        say('  %-8s z %6.1f m  t/T %5.1f/%5.1f mm  nominal %6.1f MPa (hand %6.1f, %+5.1f %%)  SCF %.3f  t_eff %.1f  -> dM_allow %6.0f MNm'
            % (g['weld'], g['z_m'], g['t_mm'], g['T_mm'], g['nominal_FE_MPa_at_415MNm'], g['nominal_hand_MPa'],
               g['FE_vs_hand_pct'], g['SCF_eq3.3.5'],
               g['t_eff_mm'], g['dM_allow_1e7_MNm']))
    worst = min(girth, key=lambda g: g['dM_allow_1e7_MNm'])
    add('Girth weld %s (z %.0f m), SCF %.3f' % (worst['weld'], worst['z_m'], worst['SCF_eq3.3.5']), 'NODOOR_FAT',
        worst['hot_spot_MPa_per_MNm'] * M_REF, 'D', worst['t_eff_mm'], 'worst girth weld, wind any side')
    gs = girth_welds(dm_extra=2.0)
    w2 = min(gs, key=lambda g: g['dM_allow_1e7_MNm'])
    say('  Sensitivity: 2 mm more misalignment than the 0.1 t inside the curve -> worst weld %s, SCF %.3f, '
        'dM_allow %.0f MNm' % (w2['weld'], w2['SCF_eq3.3.5'], w2['dM_allow_1e7_MNm']))
    add('Girth weld %s (z %.0f m), +2 mm misalignment, SCF %.3f' % (w2['weld'], w2['z_m'], w2['SCF_eq3.3.5']),
        'NODOOR_FAT', w2['hot_spot_MPa_per_MNm'] * M_REF, 'D', w2['t_eff_mm'], 'sensitivity')
    write_csv(os.path.join(OUT, 'fatigue_L22.csv'), out,
              ['detail', 'job', 'stress_at_415MNm_MPa', 'MPa_per_MNm', 'SN_curve', 'thickness_factor',
               'allowed_stress_range_1e7_MPa', 'dM_allow_base_1e7_MNm', 'note'])
    say('')
    say('Allowable damage-equivalent BASE-moment range at 1e7 cycles (DFF = 1):')
    for r in sorted(out, key=lambda r: r['dM_allow_base_1e7_MNm']):
        say('  %7.1f MNm  %-55s %-20s %s  (%.1f MPa at 415 MNm, curve %s, allowed %.1f MPa)'
            % (r['dM_allow_base_1e7_MNm'], r['detail'], r['job'], r['note'], r['stress_at_415MNm_MPa'],
               r['SN_curve'], r['allowed_stress_range_1e7_MPa']))
    with open(os.path.join(OUT, 'fatigue_summary_L22.txt'), 'w') as f:
        f.write('\n'.join(lines) + '\n')


if __name__ == '__main__':
    main()
