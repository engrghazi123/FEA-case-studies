# -*- coding: utf-8 -*-
"""
Case 19 (S20) - reads the first mode shape (bending) from the .odb files along one line of nodes (the side of the
tower and monopile at angle 0, y ~ 0, x > 0) and writes results_soil/mode1_shape_<job>.csv: z (m), u_x, u_y.
No new analysis. Run in the case folder:   abaqus python read_mode_shapes.py      (run_mode_shapes_S20.bat)
The .odb files are looked for in results_soil and in the folders that came back from the server.
"""
from __future__ import print_function
import os
from odbAccess import openOdb

JOBS = ['SOIL_NREL', 'SOIL_PY35', 'SOIL_PY38', 'SOIL_PY40', 'SOIL_PY38_WATER']
SEARCH = ['results_soil', '../S20_Case19_IEA15MW_SoilSprings/results_soil', '../S20b_Case19_WaterRuns/results_soil']
OUT = 'results_soil'


def log(msg):
    print(msg)
    with open(os.path.join(OUT, 'mode_shapes_log.txt'), 'a') as f:
        f.write(msg + '\n')


def find(job):
    for d in SEARCH:
        p = os.path.join(d, job + '.odb')
        if os.path.exists(p):
            return p
    return None


if not os.path.exists(OUT):
    os.makedirs(OUT)
for job in JOBS:
    path = find(job)
    if path is None:
        log('%s: odb not found' % job)
        continue
    try:
        odb = openOdb(path, readOnly=True)
    except Exception as exc:
        log('%s: could not open (%s)' % (job, exc))
        continue
    try:
        inst = odb.rootAssembly.instances.values()[0]
        line = {}
        for n in inst.nodes:
            x, y, z = n.coordinates
            if x > 0.0 and abs(y) < 1.0:          # the nodes on the side of the shell at angle 0
                line[n.label] = z
        step = odb.steps.values()[-1]
        fr = None
        for k in range(len(step.frames)):
            f = step.frames[k]
            if f.mode == 1:
                fr = f
                break
        if fr is None:
            fr = step.frames[1]
        u = {}
        for v in fr.fieldOutputs['U'].values:
            if v.nodeLabel in line and v.instance is not None and v.instance.name == inst.name:
                u[v.nodeLabel] = v.data
        rows = sorted((line[k], u[k][0], u[k][1]) for k in u)
        with open(os.path.join(OUT, 'mode1_shape_%s.csv' % job), 'w') as f:
            f.write('z_m,u_x,u_y\n')
            for z, ux, uy in rows:
                f.write('%.3f,%.6e,%.6e\n' % (z / 1000.0, ux, uy))
        log('%s: mode %d, %.4f Hz, %d nodes on the line, z from %.1f to %.1f m' %
            (job, fr.mode, fr.frequency, len(rows), rows[0][0] / 1000.0, rows[-1][0] / 1000.0))
    except Exception as exc:
        import traceback
        log('%s: failed: %s' % (job, traceback.format_exc()))
    finally:
        odb.close()
log('Done.')
