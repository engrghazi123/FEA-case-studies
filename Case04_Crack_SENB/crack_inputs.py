"""Shared inputs and formulas for Case 04 part 2 (L1 crack check with the FAD, L2 fatigue crack growth).
Units: N, mm, MPa.  K in N/mm^1.5 (= MPa*sqrt(mm)); divide by sqrt(1000) = 31.62 for MPa*sqrt(m).

Every number below has its source written next to it. Nothing here is fitted to the answer."""
import csv, math, os

# ---------------- Geometry: the same SENB specimen as Case 04 (ASTM E399, S/W = 4) ----------------
W, B, S = 50.0, 25.0, 200.0          # height, thickness, span (mm)
E = 210000.0                          # Young's modulus (MPa), same as the FE model
P_REF = 10000.0                       # load used in the FE runs (N)

# ---------------- Material: S355, EN 10025-2 minimum values for 16 < t <= 40 mm ----------------
SIG_Y = 345.0                         # minimum yield strength ReH (MPa) for 16 < t <= 40 mm (specimen B = 25 mm)
SIG_U = 470.0                         # minimum tensile strength Rm (MPa), range 470-630 for 3 <= t <= 100 mm
KMAT_MPA_SQRT_M = [50.0, 100.0, 150.0]  # toughness sweep (MPa*sqrt(m)) - NOT a property of S355, a sensitivity study
ROOT1000 = math.sqrt(1000.0)


def kmat_nmm(k_mpa_sqrt_m):
    return k_mpa_sqrt_m * ROOT1000


# ---------------- Stress intensity factor K (linear in load) ----------------
def _sb(P):
    return 3.0 * P * S / (2.0 * B * W * W)


def f_bakker(x):      # Bakker (1995) Int J Fract 71:323-343, eq. (20b), S/W = 4
    return (1.0731 - x * (1 - x) * (1.1980 - 5.1240 * x + 7.3327 * x ** 1.5 - 3.1403 * x * x)) / (1 + 1.8706 * x)


def f_srawley(x):     # ASTM E399 / Srawley (1976), written in the same form as Bakker
    return (1.99 - x * (1 - x) * (2.15 - 3.93 * x + 2.7 * x * x)) / (math.sqrt(math.pi) * (1 + 2 * x))


def k_formula(f, x, P):
    return _sb(P) * math.sqrt(math.pi * x * W) * f(x) / (1 - x) ** 1.5


def load_fe(base='.'):
    """FE K values of Case 04 (CPE8, tip element 0.05 mm), scaled to 1 N.  Returns sorted [(a/W, K per N)]."""
    rows = list(csv.DictReader(open(os.path.join(base, 'results_crack', 'crack_results.csv'))))
    pts = {}
    for r in rows:
        if r['status'] != 'OK' or r['element_type'] != 'CPE8' or r['tip_element_mm'] not in ('0.05',):
            continue
        pts[round(float(r['a_over_W']), 3)] = float(r['K_from_J']) / P_REF
    return sorted(pts.items())


class KSolution:
    """K(a, P) from the FE results.  Between the 7 FE crack lengths the shape of Bakker's formula is used,
    corrected by the FE/Bakker ratio (which is 0.99930...1.00015, i.e. the FE points are reproduced exactly).
    Outside a/W = 0.1 ... 0.7 (the range the FE checked) it refuses to work."""

    def __init__(self, base='.', source='FE'):
        self.source = source
        self.fe = load_fe(base)
        self.x = [p[0] for p in self.fe]
        self.ratio = [p[1] / k_formula(f_bakker, p[0], 1.0) for p in self.fe]

    def __call__(self, a, P):
        x = a / W
        if self.source == 'ASTM':
            return k_formula(f_srawley, x, P)
        if self.source == 'Bakker':
            return k_formula(f_bakker, x, P)
        if x < self.x[0] - 1e-9 or x > self.x[-1] + 1e-9:
            raise ValueError('a/W = %.4f is outside the range checked by FE (%.2f-%.2f)' % (x, self.x[0], self.x[-1]))
        for i in range(len(self.x) - 1):
            if x <= self.x[i + 1] + 1e-12:
                t = (x - self.x[i]) / (self.x[i + 1] - self.x[i])
                r = self.ratio[i] + t * (self.ratio[i + 1] - self.ratio[i])
                return r * k_formula(f_bakker, x, P)
        return self.ratio[-1] * k_formula(f_bakker, x, P)


# ---------------- Plastic collapse (limit) load of the cracked beam ----------------
# 3-point bend: P_L = 4 M_L / S.  Plane strain, von Mises, net section (ligament b = W - a):
#   C = 2/sqrt(3) = 1.155 : plastic moment of the plain ligament, no extra constraint (lower, safer value)
#   C = 1.455             : deep sharp crack, Green & Hundy (1956) constraint factor 1.26 x 1.155
LIMIT_C = {'lower (C = 1.155)': 2.0 / math.sqrt(3.0), 'deep crack (C = 1.455)': 1.455}
C_MAIN = 'lower (C = 1.155)'


def limit_load(a, C=None):
    C = LIMIT_C[C_MAIN] if C is None else C
    return C * SIG_Y * B * (W - a) ** 2 / S


# ---------------- BS 7910 / R6 Option 1 failure assessment line (continuous yielding) ----------------
MU = min(0.001 * E / SIG_Y, 0.6)
N_EXP = 0.3 * (1.0 - SIG_Y / SIG_U)
LR_MAX = (SIG_Y + SIG_U) / (2.0 * SIG_Y)


def f_fad(Lr):
    if Lr <= 1.0:
        return (1.0 + 0.5 * Lr * Lr) ** -0.5 * (0.3 + 0.7 * math.exp(-MU * Lr ** 6))
    if Lr < LR_MAX:
        return f_fad(1.0) * Lr ** ((N_EXP - 1.0) / (2.0 * N_EXP))
    return 0.0


def fails(Kr, Lr):
    """True if the point (Lr, Kr) is on or outside the failure line."""
    return Lr >= LR_MAX or Kr >= f_fad(Lr)


# ---------------- BS 7910 two-stage mean crack growth law, steel in air, R >= 0.5 ----------------
# (constants as listed by TWI, 'Fatigue crack growth rate of modern grade S355 steel', Table 1)
# da/dN in mm/cycle, dK in N/mm^1.5
PARIS = {'A1': 4.80e-18, 'm1': 5.10, 'A2': 5.86e-13, 'm2': 2.88, 'dK_T': 196.0}


def dadn(dK):
    p = PARIS
    if dK < p['dK_T']:
        return p['A1'] * dK ** p['m1']
    return p['A2'] * dK ** p['m2']


# ---------------- Critical crack length (used by L1 and L2) ----------------
def crit_a(kmat, C, Ksol, P):
    """Smallest a (a/W 0.1-0.7) where the point reaches the failure line. Bisection on a fine scan."""
    def g(a):
        lr = P / limit_load(a, C)
        if lr >= LR_MAX:
            return 1.0
        return Ksol(a, P) / kmat - f_fad(lr)
    lo, hi = 0.1 * W, 0.7 * W
    if g(lo) >= 0:
        return lo, 'already at a/W = 0.1'
    n = 600
    prev = lo
    for j in range(1, n + 1):
        a = lo + (hi - lo) * j / n
        if g(a) >= 0:
            l, h = prev, a
            for _ in range(60):
                m = 0.5 * (l + h)
                if g(m) >= 0: h = m
                else: l = m
            lr = P / limit_load(h, C)
            mode = 'collapse cut-off (Lr = Lr,max)' if lr >= LR_MAX - 1e-6 else 'Kr meets f(Lr), Lr = %.3f' % lr
            return h, mode
        prev = a
    return None, 'safe up to a/W = 0.7'
