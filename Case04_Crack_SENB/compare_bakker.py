"""Compares the FE results (results_crack/crack_results.csv) with two published solutions for the
three-point bend specimen (S/W = 4):
  - Srawley (1976), the formula in ASTM E399
  - Bakker (1995), Int. J. Fracture 71, 323-343, equation (20b): accounts for the effect of the
    concentrated load on the bending stresses (the old formula overestimates K for shallow cracks).
Both are written as K = sigma_b * sqrt(pi*a) * f(a/W) / (1 - a/W)^1.5 with sigma_b = 3PS/(2BW^2).
Usage: python compare_bakker.py results_crack   ->  results_crack/comparison_bakker.csv"""
import csv, math, os, sys
d = sys.argv[1] if len(sys.argv) > 1 else 'results_crack'
P, S, B, W = 10000.0, 200.0, 25.0, 50.0
sb = 3 * P * S / (2 * B * W * W)
def f_srawley(x):
    return (1.99 - x * (1 - x) * (2.15 - 3.93 * x + 2.7 * x * x)) / (math.sqrt(math.pi) * (1 + 2 * x))
def f_bakker(x):
    return (1.0731 - x * (1 - x) * (1.1980 - 5.1240 * x + 7.3327 * x ** 1.5 - 3.1403 * x * x)) / (1 + 1.8706 * x)
def k(f, x):
    return sb * math.sqrt(math.pi * x * W) * f(x) / (1 - x) ** 1.5
rows = [r for r in csv.DictReader(open(os.path.join(d, 'crack_results.csv'))) if r['status'] == 'OK']
out = open(os.path.join(d, 'comparison_bakker.csv'), 'w')
out.write('study,element_type,a_over_W,tip_element_mm,K_FE,K_Srawley_ASTM,K_Bakker1995,FE_vs_Srawley_pct,FE_vs_Bakker_pct\n')
for r in rows:
    x, kfe = float(r['a_over_W']), float(r['K_from_J'])
    ks, kb = k(f_srawley, x), k(f_bakker, x)
    line = '%s,%s,%.2f,%s,%.2f,%.2f,%.2f,%.3f,%.3f' % (r['study'], r['element_type'], x, r['tip_element_mm'], kfe, ks, kb,
                                                         100 * (kfe - ks) / ks, 100 * (kfe - kb) / kb)
    out.write(line + '\n'); print(line)
out.close()
