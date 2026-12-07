# -*- coding: utf-8 -*-
"""Case 13b (S14) - MESH CHECK of the Case 13 dent results (LS-DYNA). Same model as Case 13 (monopile_dent_k.py,
copied here unchanged), only the element size is smaller: h = 0.172 sqrt(R t) / f with f = 2 (half size) or 4.
Jobs (tube D = 10 m, rigid plate B = 0.5 D, both ends fixed):
  DT160_B0p5_M2, DT160_B0p5_M4   tube 4 D long, D/t 160 (step 1 model): elements 1/2 and 1/4 of the Case 13 size
  DT160_B0p5_L16_M2              tube 16 D long, D/t 160 (length study): 1/2 size
  DT240_B0p5_L16_M2              tube 16 D long, D/t 240 (largest FE / DNV, 1.95): 1/2 size
Compare with the Case 13 runs DT160_B0p5, DT160_B0p5_L16, DT240_B0p5_L16 (force at w/D = 0.05-0.20 and the 11 MJ dent).
Follow-up S14b (7 Dec 2026): the h / 4 run snapped inward at 0.09 D with hourglass energy 8 % of the internal energy,
and the h / 2 run dropped at 0.16 D. Are these drops real or hourglass modes of the reduced-integration shells? Same two
models with fully integrated shells ELFORM 16 (hourglass type 8, as the Case 13 run DT160_B0p5_EF16):
  DT160_B0p5_M4_EF16, DT160_B0p5_M2_EF16
Usage: python make_jobs_S14.py        -> runs/<job>/<job>.k for JOBS (S14)
       python make_jobs_S14.py S14b   -> runs/<job>/<job>.k for JOBS_B (S14b)
"""
from __future__ import print_function
import os
import monopile_dent_k as m

H0 = 0.172                                   # Case 13 element-size rule
JOBS = [('DT160_B0p5_M2', 160, 2, 4.0), ('DT160_B0p5_M4', 160, 4, 4.0),
        ('DT160_B0p5_L16_M2', 160, 2, 16.0), ('DT240_B0p5_L16_M2', 240, 2, 16.0)]
JOBS_B = [('DT160_B0p5_M4_EF16', 160, 4, 4.0), ('DT160_B0p5_M2_EF16', 160, 2, 4.0)]   # ELFORM 16

if __name__ == '__main__':
    import sys
    root = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'runs')
    sel, ef = (JOBS_B, 16) if 'S14b' in sys.argv[1:] else (JOBS, 2)
    for job, dt, f, ld in sel:
        m.H_RULE = H0 / f
        r = m.write_job(job, dt, 0.5, ef, m.END, root, l_over_d=ld)
        print('%-18s h %5.1f mm  t %6.2f  %7d shells (%d x %d)  end %.3f s' % (r['job'], r['h'], r['t'], r['n_el'], r['nc'], r['nz'], r['end']))
