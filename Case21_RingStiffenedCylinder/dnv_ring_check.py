# -*- coding: utf-8 -*-
"""
Case 21 (S23) - hand check with DNVGL-RP-C202 (July 2017, amended Sept 2018), characteristic values (gamma_M = 1),
for a ring-stiffened cylinder under external hydrostatic pressure (end caps closed).
  (a) shell buckling between rings: Sec. 3.2 + 3.4.2 (hydrostatic: psi 2, xi 1.04 sqrt(Z_l), rho 0.6) with the
      circumferential stress midway between rings, Eq. (2.2.14) (zeta Eq. 2.2.10, l_eo Eq. 2.2.13, alpha Eq. 2.2.12);
      axial stress from the end caps is NOT added (note 2 of Table 3-2).
  (b) panel ring buckling (general instability incl. the rings): Sec. 3.5.2.7, Eq. (3.5.14)-(3.5.28), with gamma_M = 1
      (the factor 0.75 of Eq. 3.5.14 is part of the formula and is kept).
  (c) yield of the shell midway between rings and of the ring (von Mises, membrane): for information.
Units: N, mm, MPa.  Run: python dnv_ring_check.py  -> prints a table and writes results_ring/dnv_check.csv
"""
from __future__ import print_function
import math, os, csv

E, NU, FY = 210000.0, 0.3, 355.0
R_SHELL = 4000.0          # mid-surface radius of the shell
T = 20.0                  # shell thickness
L_TOT = 12000.0           # distance between bulkheads (L in Eq. 3.5.21)
# ring: (name, spacing l, web height hw, web thickness tw, flange width bf, flange thickness tf); rings inside the shell
RINGS = [
    ('FLAT_180x20', 1000.0, 180.0, 20.0, 0.0, 0.0),
    ('TEE_300', 1000.0, 300.0, 15.0, 150.0, 20.0),
    ('TEE_450', 1000.0, 450.0, 18.0, 220.0, 30.0),
    ('TEE_300_L750', 750.0, 300.0, 15.0, 150.0, 20.0),
]


def ring_props(l, hw, tw, bf, tf, leff):
    """Ring section with an effective shell flange of width leff. Distances measured radially inwards from the shell
    mid-surface. Returns A_R (ring only), centroid zc of ring+shell from the shell mid-surface, I_h (ring+shell about
    its own centroid), r_f (radius to the ring flange), z_t (outer edge of ring flange to centroid)."""
    parts = [(leff * T, 0.0, leff * T ** 3 / 12.0),
             (hw * tw, T / 2.0 + hw / 2.0, tw * hw ** 3 / 12.0)]
    if bf > 0:
        parts.append((bf * tf, T / 2.0 + hw + tf / 2.0, bf * tf ** 3 / 12.0))
    A = sum(p[0] for p in parts)
    zc = sum(p[0] * p[1] for p in parts) / A
    I = sum(p[2] + p[0] * (p[1] - zc) ** 2 for p in parts)
    A_R = hw * tw + bf * tf
    d_out = T / 2.0 + hw + tf                    # shell mid-surface to the inner edge of the ring (its free edge)
    r_f = R_SHELL - d_out
    z_t = d_out - zc
    return A_R, zc, I, r_f, z_t


def check(name, l, hw, tw, bf, tf):
    r, t = R_SHELL, T
    sq = math.sqrt(r * t)
    beta = l / (1.56 * sq)                                                            # (2.2.11)
    leo_exact = l / beta * (math.cosh(2 * beta) - math.cos(2 * beta)) / (math.sinh(2 * beta) + math.sin(2 * beta))   # (2.2.13)
    leo = min(l, 1.56 * sq)                                                           # simplification allowed in [2.2.4]
    zeta = max(0.0, 2.0 * (math.sinh(beta) * math.cos(beta) + math.cosh(beta) * math.sin(beta))
               / (math.sinh(2 * beta) + math.sin(2 * beta)))                          # (2.2.10)
    lef = min(1.56 * sq / (1 + 12 * t / r), l)                                         # (3.5.3), (3.5.4): shell flange in I_h
    A_R, zc, Ih, rf, zt = ring_props(l, hw, tw, bf, tf, lef)
    alpha = A_R / (leo * t)                                                           # (2.2.12)
    # (a) shell buckling between rings, hydrostatic pressure
    Zl = l * l / (r * t) * math.sqrt(1 - NU ** 2)                                     # (3.4.3)
    psi, xi, rho = 2.0, 1.04 * math.sqrt(Zl), 0.6
    C = psi * math.sqrt(1 + (rho * xi / psi) ** 2)                                    # (3.4.2)
    fEh = C * math.pi ** 2 * E / (12 * (1 - NU ** 2)) * (t / l) ** 2                  # (3.4.1)
    lam2 = FY / fEh                                                                   # (3.2.2) with sigma_j = sigma_h only
    fks = FY / math.sqrt(1 + lam2 ** 2)                                               # (3.2.1)
    kh = 1.0 - alpha * (1 - NU / 2.0) * zeta / (alpha + 1.0)                          # (2.2.14): sigma_h = p r/t * kh
    p_shell = fks * t / (r * kh)
    p_shell_el = fEh * t / (r * kh)                                                   # elastic, for the LBA check
    # (b) panel ring buckling, Sec. 3.5.2.7
    L = L_TOT
    ZL = L * L / (r * t) * math.sqrt(1 - NU ** 2)                                     # (3.5.22)
    aB = 12 * (1 - NU ** 2) * Ih / (l * t ** 3)                                       # (3.5.23)
    a = A_R / (leo * t)                                                               # (3.5.24)
    C1 = 2 * (1 + aB) / (1 + a) * (math.sqrt(1 + 0.27 * ZL / math.sqrt(1 + aB)) - aB / (1 + aB))   # (3.5.21)
    C2 = 2 * math.sqrt(1 + 0.27 * ZL)                                                 # (3.5.28)
    fE = C1 * math.pi ** 2 * E / (12 * (1 - NU ** 2)) * (t / L) ** 2                  # (3.5.20)
    fr = FY                                                                           # (3.5.17)/(3.5.18) checked below
    lamb = math.sqrt(fr / fE)                                                         # (3.5.16)
    ih2 = Ih / (A_R + leo * t)                                                        # (3.5.27)
    d0 = 0.005 * r                                                                    # (3.5.26)
    mu = zt * d0 / ih2 * rf / r * l / leo * (1 - C2 / C1) / (1 - NU / 2.0)             # (3.5.25)
    q = 1 + mu + lamb ** 2
    fk = fr * (q - math.sqrt(q * q - 4 * lamb ** 2)) / (2 * lamb ** 2)                # (3.5.15)
    p_ring = 0.75 * fk * t * rf * (1 + A_R / (leo * t)) / (r * r * (1 - NU / 2.0))     # (3.5.14), gamma_M = 1
    slender_ok = (hw <= 0.4 * tw * math.sqrt(E / FY)) if bf == 0 else (hw <= 1.35 * tw * math.sqrt(E / FY))
    # (c) membrane yield midway between rings (von Mises with axial p r / 2t)
    s_h = r / t * kh
    s_x = r / (2 * t)
    p_yield = FY / math.sqrt(s_h ** 2 + s_x ** 2 - s_h * s_x)
    return dict(ring=name, l=l, beta=round(beta, 3), leo=round(leo, 1), leo_exact=round(leo_exact, 1), zeta=round(zeta, 4),
                A_R=A_R, alpha=round(alpha, 4), I_h_mm4=round(Ih, 0), r_f=round(rf, 1), z_t=round(zt, 1),
                Z_l=round(Zl, 2), fEh=round(fEh, 1), fks=round(fks, 1), p_shell_MPa=round(p_shell, 4),
                p_shell_elastic_MPa=round(p_shell_el, 4), C1=round(C1, 3), C2=round(C2, 3), fE=round(fE, 1),
                lambda_bar=round(lamb, 3), mu=round(mu, 3), fk=round(fk, 1), p_ring_MPa=round(p_ring, 4),
                p_DNV_MPa=round(min(p_shell, p_ring), 4), governs='shell' if p_shell < p_ring else 'panel ring',
                p_yield_MPa=round(p_yield, 4), ring_slenderness_ok=slender_ok)


if __name__ == '__main__':
    rows = [check(*rg) for rg in RINGS]
    for r_ in rows:
        print(r_)
    out = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'results_ring')
    if not os.path.isdir(out):
        os.makedirs(out)
    with open(os.path.join(out, 'dnv_check.csv'), 'w') as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)
