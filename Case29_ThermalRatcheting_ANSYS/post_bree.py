# -*- coding: utf-8 -*-
"""reads <job>_strain.csv: hoop strain (middle of the wall) at the end of each cycle, and the growth per cycle"""
import numpy as np
RM = 100.


def read(folder, job):
    p = np.genfromtxt('%s/%s_points.csv' % (folder, job), delimiter=',', skip_header=1); a = np.genfromtxt('%s/%s_strain.csv' % (folder, job), delimiter=',', skip_header=1); ns = int(a[:, 0].max()); e = np.full((ns, len(p)), np.nan); e[a[:, 0].astype(int)-1, a[:, 1].astype(int)-1] = a[:, 2]/RM; return p, e[0::2]     # after pressure, then cold after each cycle


if __name__ == '__main__':
    import sys; from bree_check import run
    p, h = read('.', sys.argv[1]); o = run(p[:, 1], p[:, 2], 'tube', len(h)-1, 12, 120)[1:, :, 0]
    print('cycles', len(h)-1)
    for k in range(len(p)): print('X %.1f Y %.1f  last growth per cycle ANSYS %.1f own %.1f e-6 | total %.0f own %.0f' % (p[k, 1], p[k, 2], (h[-1]-h[-2])[k]*1e6, (o[-1]-o[-2])[k]*1e6, h[-1, k]*1e6, o[-1, k]*1e6))
