# -*- coding: utf-8 -*-
"""
Case 20 (S22) - hand check of the ultimate compressive strength of a stiffened panel (plate + longitudinal stiffener)
with the load-end shortening curves of DNV-CG-0128 (December 2023), Appendix E [3.3] (the same curves as the IACS
common structural rules for hull girder ultimate strength):
  [3.3.3] beam-column buckling   sigma_CR1,   [3.3.4] torsional buckling   sigma_CR2 (sigma_ET from Sec.3 [3.3.4]),
  [3.3.5] web local buckling of flanged profiles   sigma_CR3,   [3.3.6] web local buckling of flat bars   sigma_CR4.
For each mode the curve sigma_CR(eps) is evaluated for relative strains eps = 0 ... 3; its largest value is the
ultimate stress of that mode; the panel ultimate stress is the smallest of these. All stresses are averaged over
the stiffener + the full plate width s (A_s + s t), the same quantity as the FE average stress.
Units: N, mm, MPa (the formulas of the guideline in cm / m units are written here in mm).
Run: python dnv_panel_check.py -> results_panel/dnv_check.csv
"""
from __future__ import print_function
import math, os, csv

E, NU, FY = 210000.0, 0.3, 355.0
# name: (span l, spacing s, plate t, web hw, web tw, flange bf, flange tf)
PANELS = {
    'P1_T250_t15': (3000.0, 800.0, 15.0, 250.0, 10.0, 100.0, 14.0),
    'P2_T250_t11': (3000.0, 800.0, 11.0, 250.0, 10.0, 100.0, 14.0),
    'P3_FB200_t15': (3000.0, 800.0, 15.0, 200.0, 14.0, 0.0, 0.0),
    'P4_T250_t15_L4500': (4500.0, 800.0, 15.0, 250.0, 10.0, 100.0, 14.0),
}


def section(bp, t, hw, tw, bf, tf):
    """Plate of width bp (z = 0 at plate mid-surface) + stiffener above. Returns area, NA height, I, l_pE, l_sE."""
    parts = [(bp * t, 0.0, bp * t ** 3 / 12.0), (hw * tw, t / 2 + hw / 2, tw * hw ** 3 / 12.0)]
    if bf > 0:
        parts.append((bf * tf, t / 2 + hw + tf / 2, bf * tf ** 3 / 12.0))
    A = sum(p[0] for p in parts)
    zc = sum(p[0] * p[1] for p in parts) / A
    I = sum(p[2] + p[0] * (p[1] - zc) ** 2 for p in parts)
    l_pE = zc + t / 2.0                      # NA to the bottom of the plate
    l_sE = t / 2.0 + hw + tf - zc            # NA to the top of the stiffener
    return A, zc, I, l_pE, l_sE


def sigma_ET(l, s, t, hw, tw, bf, tf):
    """Sec.3 [3.3.4], Table 5 (all in mm): elastic torsional buckling reference stress, smallest over m_tor."""
    if bf > 0:
        Aw, Af = hw * tw, bf * tf
        ef = hw + tf / 2.0
        Ip = Aw * (ef - 0.5 * tf) ** 2 / 3.0 + Af * ef ** 2
        IT = (ef - 0.5 * tf) * tw ** 3 / 3.0 * (1 - 0.63 * tw / (ef - 0.5 * tf)) + bf * tf ** 3 / 3.0 * (1 - 0.63 * tf / bf)
        Iw = bf ** 3 * tf * ef ** 2 / 12.0
        fix = 1.0 / (3 * s / t ** 3 + 2 * hw / tw ** 3)
    else:
        Ip = hw ** 3 * tw / 3.0
        IT = hw * tw ** 3 / 3.0 * (1 - 0.63 * tw / hw)
        Iw = hw ** 3 * tw ** 3 / 36.0
        fix = t ** 3 / (3 * s)
    best = None
    for m in range(1, 40):
        v = E / Ip * ((m * math.pi / l) ** 2 * Iw + IT / (2 * (1 + NU)) + (l / (m * math.pi)) ** 2 * fix)
        if best is None or v < best[0]:
            best = (v, m)
    return best


def curves(l, s, t, hw, tw, bf, tf):
    As = hw * tw + bf * tf
    Ap = s * t
    sET, mtor = sigma_ET(l, s, t, hw, tw, bf, tf)
    sE4 = 160000.0 * (tw / hw) ** 2
    out = {'CR1 beam-column': [], 'CR2 torsional': []}
    out['CR3 web (flanged)' if bf > 0 else 'CR4 web (flat bar)'] = []
    eps_list = [0.01 * k for k in range(1, 301)]
    for e in eps_list:
        Phi = min(e, 1.0)
        bE_ = 1e9 if e == 0 else s / t * math.sqrt(FY * e / E)                     # beta_E
        bE = (2.25 / bE_ - 1.25 / bE_ ** 2) * s if bE_ > 1.25 else s                # b_E
        bE1 = s / bE_ if bE_ > 1.0 else s                                           # b_E1
        A_E, zc, I_E, lpE, lsE = section(bE1, t, hw, tw, bf, tf)
        ReHB = FY                                                                   # same steel for plate and stiffener
        sE1 = math.pi ** 2 * E * I_E / (A_E * l ** 2)
        sC1 = sE1 / e if sE1 <= ReHB / 2 * e else ReHB * (1 - ReHB * e / (4 * sE1))
        out['CR1 beam-column'].append(Phi * sC1 * (As + bE * t) / (As + Ap))
        sC2 = sET / e if sET <= FY / 2 * e else FY * (1 - FY * e / (4 * sET))
        sCP = (2.25 / bE_ - 1.25 / bE_ ** 2) * FY if bE_ > 1.25 else FY
        out['CR2 torsional'].append(Phi * (As * sC2 + Ap * sCP) / (As + Ap))
        if bf > 0:
            bw = hw / tw * math.sqrt(FY * e / E)
            hwe = (2.25 / bw - 1.25 / bw ** 2) * hw if bw >= 1.25 else hw
            out['CR3 web (flanged)'].append(Phi * (bE * t * FY + (hwe * tw + bf * tf) * FY) / (s * t + hw * tw + bf * tf))
        else:
            sC4 = sE4 / e if sE4 <= FY / 2 * e else FY * (1 - FY * e / (4 * sE4))
            out['CR4 web (flat bar)'].append(Phi * (Ap * sCP + As * sC4) / (Ap + As))
    return eps_list, out, dict(sigma_ET=sET, m_tor=mtor, sigma_E4=sE4, A_s=As, A_p=Ap)


def check(name):
    l, s, t, hw, tw, bf, tf = PANELS[name]
    eps, out, info = curves(l, s, t, hw, tw, bf, tf)
    peaks = {k: (max(v), eps[v.index(max(v))]) for k, v in out.items()}
    gov = min(peaks, key=lambda k: peaks[k][0])
    beta_plate = s / t * math.sqrt(FY / E)
    A0, zc0, I0, _, _ = section(s, t, hw, tw, bf, tf)
    r = dict(panel=name, span=l, s=s, t=t, hw=hw, tw=tw, bf=bf, tf=tf, beta_plate=round(beta_plate, 3),
             column_slenderness=round(l / math.pi * math.sqrt(FY * A0 / (E * I0)), 3),
             sigma_ET=round(info['sigma_ET'], 1), m_tor=info['m_tor'])
    for k, (v, e) in peaks.items():
        r[k.split()[0] + '_max_MPa'] = round(v, 1)
        r[k.split()[0] + '_at_eps'] = round(e, 2)
    r['DNV_ultimate_MPa'] = round(peaks[gov][0], 1)
    r['DNV_ultimate_over_fy'] = round(peaks[gov][0] / FY, 3)
    r['governing_mode'] = gov
    return r


if __name__ == '__main__':
    rows = [check(n) for n in PANELS]
    keys = []
    for r in rows:
        for k in r:
            if k not in keys:
                keys.append(k)
    for r in rows:
        print(r)
    out = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'results_panel')
    if not os.path.isdir(out):
        os.makedirs(out)
    with open(os.path.join(out, 'dnv_check.csv'), 'w') as f:
        w = csv.DictWriter(f, fieldnames=keys)
        w.writeheader()
        w.writerows(rows)
