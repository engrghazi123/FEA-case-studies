# -*- coding: utf-8 -*-
"""L24: export the out-of-plane mode shapes (U3) of CAMP_M at 0 and 9000 rpm for the same-scale pictures.
RUN (from results_L24): abaqus python ..\\export_L24_modes.py  ->  L24_modes_F0.csv, L24_modes_F9000.csv
Columns: node, x, y, then U3 of modes 1-24 (frequency in Hz in the header)."""
from __future__ import print_function
import traceback
from odbAccess import openOdb

try:
    odb = openOdb('CAMP_M.odb', readOnly=True)
    inst = list(odb.rootAssembly.instances.values())[0]
    xy = dict((n.label, n.coordinates) for n in inst.nodes)
    for stp in ('F0', 'F9000'):
        st = odb.steps[stp]
        cols, head = [], []
        for k in range(1, min(25, len(st.frames))):
            fr = st.frames[k]
            d = {}
            for blk in fr.fieldOutputs['U'].bulkDataBlocks:
                for lab, v in zip(blk.nodeLabels, blk.data):
                    d[int(lab)] = float(v[2])
            cols.append(d)
            head.append('m%d_%.3fHz' % (fr.mode, fr.frequency))
        labs = sorted(xy)
        with open('L24_modes_%s.csv' % stp, 'w') as f:
            f.write('node,x,y,' + ','.join(head) + '\n')
            for lab in labs:
                f.write('%d,%.4f,%.4f,' % (lab, xy[lab][0], xy[lab][1]) + ','.join('%.6g' % c.get(lab, 0.0) for c in cols) + '\n')
        print('written L24_modes_%s.csv (%d modes)' % (stp, len(cols)))
    odb.close()
except Exception:
    traceback.print_exc()
