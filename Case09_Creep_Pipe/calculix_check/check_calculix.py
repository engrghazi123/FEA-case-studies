"""Compare the CalculiX steady-state hoop stress with the closed-form
(Norton, thick pipe, closed ends) solution.
Run CalculiX first:  ccx Tn1_ccx   ccx Tn3_ccx   ccx TP91_ccx
Then:                python check_calculix.py   -> calculix_vs_closed_form.csv
"""
import re, csv
a, b, p = 114.3, 177.8, 16.55                 # inner radius, outer radius (mm), pressure (MPa)
cases = {'Tn1': 1.0, 'Tn3': 3.0, 'TP91': 8.462}

def closed_form(r, n):
    m = 2.0 / n
    return p * ((m - 1) * (b / r) ** m + 1) / ((b / a) ** m - 1)

out = []
for job, n in cases.items():
    txt = open(job + '_ccx.dat').read().split('stresses (elem')[-1]   # last time point (100 000 h)
    d = {}
    for l in txt.splitlines()[1:]:
        if re.match(r'\s+\d+\s+\d+\s+-?\d', l):
            s = l.split(); d.setdefault(int(s[0]), set()).add(round(float(s[4]), 6))  # s[4] = hoop (z after expansion)
    els = sorted(d); h = (b - a) / len(els); g = h / (2 * 3 ** 0.5)
    for i, e in enumerate(els):
        lo, hi = min(d[e]), max(d[e])
        rc = a + h * (i + 0.5)
        r1, r2 = rc - g, rc + g
        c1, c2 = closed_form(r1, n), closed_form(r2, n)
        pairs = [(r1, lo, c1), (r2, hi, c2)] if abs(lo - c1) + abs(hi - c2) <= abs(lo - c2) + abs(hi - c1) else [(r1, hi, c1), (r2, lo, c2)]
        for r, s, c in pairs:
            out.append([job, n, round(r, 3), round(s, 4), round(c, 4), round(s - c, 4)])
with open('calculix_vs_closed_form.csv', 'w', newline='') as f:
    w = csv.writer(f); w.writerow(['job', 'n', 'r_mm', 'hoop_calculix_MPa', 'hoop_closed_form_MPa', 'diff_MPa']); w.writerows(out)
for job in cases:
    print(job, 'max |diff| =', max(abs(x[5]) for x in out if x[0] == job), 'MPa')
