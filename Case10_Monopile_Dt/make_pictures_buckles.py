# -*- coding: utf-8 -*-
"""
L17 - pictures from existing .odb files, no new analysis (Abaqus/CAE without the window, CAE licence only).
  Case 10: perfect tubes D/t 160 / 200 / 240 and class C D/t 200 / 240 (bending), at the peak moment and at the end.
  Case 03: IEA 15 MW tower with the door (step 7), class A and class C, bare door and door with frame, at the peak and at the end.
The .odb files are found by searching (max. 5 folder levels) below the folders in ROOTS for <result folder>\<job>.odb.
Writes figures_L17\pic_*.png and figures_L17\pictures_log.txt (bring back only figures_L17).
Also writes for every picture where the largest plastic strain is (height / position along the tube).
"""
from __future__ import print_function
import os, sys, math
try:
    import builtins as _bi
except ImportError:
    import __builtin__ as _bi
bsum = _bi.sum      # Abaqus replaces sum() with its field-output version
from abaqus import session
from abaqusConstants import *
from caeModules import *
from driverUtils import executeOnCaeStartup
executeOnCaeStartup()

OUT = 'figures_L17'
if not os.path.isdir(OUT):
    os.makedirs(OUT)
HOME = os.environ.get('USERPROFILE', '')
ROOTS = [r for r in [os.environ.get('PIC_ROOT', ''), os.path.abspath('..'),
                     os.path.join(HOME, 'OneDrive', 'Documents', 'Abaqus'), os.path.join(HOME, 'Documents', 'Abaqus'),
                     os.path.join(HOME, 'OneDrive', 'Documents'), os.path.join(HOME, 'Documents')] if r and os.path.isdir(r)]

# (result folder name, job, ('peak', increment) or ('last', 0), variable, deformation scale, view, file name)
PICS = [
    # Case 10: the .odb keeps every 10th increment; the peak is at increment 25 (D/t 200, 240) and 33 (D/t 160)
    ('results_dt', 'DT160_GMNA', ('peak', 40), 'PEEQ', 5.0, 'tube', 'pic_C10_DT160_perfect_after_peak'),
    ('results_dt', 'DT200_GMNA', ('peak', 30), 'PEEQ', 5.0, 'tube', 'pic_C10_DT200_perfect_after_peak'),
    ('results_dt', 'DT240_GMNA', ('peak', 30), 'PEEQ', 5.0, 'tube', 'pic_C10_DT240_perfect_after_peak'),
    ('results_dt', 'DT200_GMNA', ('peak', 20), 'PEEQ', 5.0, 'tube', 'pic_C10_DT200_perfect_before_peak'),
    ('results_dt', 'DT240_GMNA', ('peak', 20), 'PEEQ', 5.0, 'tube', 'pic_C10_DT240_perfect_before_peak'),
    ('results_dt', 'DT160_GMNA', ('last', 0), 'PEEQ', 1.0, 'tube', 'pic_C10_DT160_perfect_end'),
    ('results_dt', 'DT200_GMNA', ('last', 0), 'PEEQ', 1.0, 'tube', 'pic_C10_DT200_perfect_end'),
    ('results_dt', 'DT240_GMNA', ('last', 0), 'PEEQ', 1.0, 'tube', 'pic_C10_DT240_perfect_end'),
    ('results_dt', 'DT200_C', ('peak', 20), 'PEEQ', 5.0, 'tube', 'pic_C10_DT200_classC_after_peak'),
    ('results_dt', 'DT240_C', ('peak', 20), 'PEEQ', 5.0, 'tube', 'pic_C10_DT240_classC_after_peak'),
    ('results_dt', 'DT240_C', ('last', 0), 'PEEQ', 1.0, 'tube', 'pic_C10_DT240_classC_end'),
    ('results_step7', 'DOOR_W_ALL_A_DIST', ('peak', 40), 'PEEQ', 10.0, 'door', 'pic_C03_door_A_peak'),
    ('results_step7', 'DOOR_W_ALL_A_DIST', ('last', 0), 'PEEQ', 3.0, 'door', 'pic_C03_door_A_end'),
    ('results_step7', 'DOORFR_W_ALL_A_DIST', ('last', 0), 'PEEQ', 10.0, 'door', 'pic_C03_doorframe_A_end'),
    ('results_step7_C', 'DOOR_W_ALL_C_DIST', ('last', 0), 'PEEQ', 3.0, 'door', 'pic_C03_door_C_end'),
    ('results_step7_C', 'DOORFR_W_ALL_C_DIST', ('last', 0), 'PEEQ', 3.0, 'door', 'pic_C03_doorframe_C_end'),
    ('results_step7', 'DOOR_W_ALL_A_DIST', ('last', 0), 'PEEQ', 3.0, 'towerall', 'pic_C03_door_A_end_whole'),
]
LIMITS = {'PEEQ': (0.0, 0.02), 'MISES': (0.0, 355.0)}
DOOR_YC = 3500.0   # mm, door centre height (step 7 script)
_cache = {}


def log(msg):
    print(msg)
    with open(os.path.join(OUT, 'pictures_log.txt'), 'a') as f:
        f.write(msg + '\n')


def find_odb(folder, job):
    key = (folder, job)
    if key in _cache:
        return _cache[key]
    want = job.lower() + '.odb'
    for root in ROOTS:
        base = root.rstrip('\\/').count(os.sep)
        for d, subs, files in os.walk(root):
            if d.count(os.sep) - base >= 5:
                subs[:] = []
            subs[:] = [s for s in subs if not s.startswith('.') and s.lower() not in ('appdata', '_archive')]
            if os.path.basename(d).lower() == folder.lower():
                for fn in files:
                    if fn.lower() == want:
                        _cache[key] = os.path.join(d, fn)
                        return _cache[key]
    _cache[key] = None
    return None


def open_odb(path):
    try:
        return session.openOdb(name=path, readOnly=True)
    except Exception as exc:
        new = os.path.join(OUT, '_upgraded_' + os.path.basename(path))
        if not os.path.exists(new):
            log('  upgrading %s (%s)' % (path, str(exc)[:80]))
            session.upgradeOdb(existingOdbPath=path, upgradedOdbPath=new)
        return session.openOdb(name=new, readOnly=True)


def frame_index(step, which):
    kind, val = which
    n = len(step.frames)
    if kind == 'last':
        return n - 1
    best, bi = 1e9, n - 1
    for i in range(n):
        d = abs(step.frames[i].incrementNumber - val)
        if d < best:
            best, bi = d, i
    return bi


def where_peeq(odb, fr):
    """largest PEEQ: value and the centre of that element (x, y, z in mm)"""
    try:
        fo = fr.fieldOutputs['PEEQ']
    except Exception:
        return None
    best, lab, inst = -1.0, None, None
    for v in fo.values:
        if v.data > best:
            best, lab, inst = v.data, v.elementLabel, v.instance
    if lab is None:
        return None
    try:
        el = inst.getElementFromLabel(lab)
        xs = [inst.getNodeFromLabel(n).coordinates for n in el.connectivity]
        c = [bsum([float(p[i]) for p in xs]) / len(xs) for i in range(3)]
    except Exception:
        c = [float('nan')] * 3
    return best, c


def set_view(vp, view):
    vp.restore()
    if view == 'tube':      # tube axis = y (20 m), bending about z: look from the side, a little from above
        vp.setValues(width=160.0, height=220.0)
        session.pngOptions.setValues(imageSize=(1600, 2200))
        vp.view.setViewpoint(viewVector=(-1.0, 0.15, 0.45), cameraUpVector=(0.0, 1.0, 0.0))
        vp.view.fitView()
        try:
            vp.view.zoom(zoomFactor=0.9)
            vp.view.pan(xFraction=0.12, yFraction=0.0)
        except Exception as exc:
            log('  (pan not done: %s)' % exc)
    elif view == 'towerall':
        vp.setValues(width=100.0, height=220.0)
        session.pngOptions.setValues(imageSize=(1000, 2200))
        vp.view.setViewpoint(viewVector=(1.0, 0.0, 0.35), cameraUpVector=(0.0, 1.0, 0.0))
        vp.view.fitView()
    else:                   # door: close-up of the lower tower, seen from the door side (+x)
        vp.setValues(width=200.0, height=200.0)
        session.pngOptions.setValues(imageSize=(2000, 2000))
        vp.view.setViewpoint(viewVector=(1.0, 0.12, 0.35), cameraUpVector=(0.0, 1.0, 0.0))
        vp.view.fitView()
        try:
            v = (1.0, 0.12, 0.35)
            n = math.sqrt(v[0] * v[0] + v[1] * v[1] + v[2] * v[2])
            tgt = (0.0, DOOR_YC + 3000.0, 0.0)
            pos = (tgt[0] + 300000.0 * v[0] / n, tgt[1] + 300000.0 * v[1] / n, tgt[2] + 300000.0 * v[2] / n)
            vp.view.setValues(projection=PARALLEL, cameraPosition=pos, cameraTarget=tgt,
                              cameraUpVector=(0.0, 1.0, 0.0), width=22000.0, height=22000.0)
        except Exception as exc:
            log('  (door close-up not set, whole tower shown: %s)' % exc)


def picture(folder, job, which, var, scale, view, name):
    path = find_odb(folder, job)
    if path is None:
        log('MISSING %s\\%s.odb (searched below: %s)' % (folder, job, '; '.join(ROOTS)))
        return
    odb = open_odb(path)
    try:
        vp = session.viewports[session.currentViewportName]
        vp.setValues(displayedObject=odb)
        sname = list(odb.steps.keys())[-1]
        step = odb.steps[sname]
        fi = frame_index(step, which)
        vp.odbDisplay.setFrame(step=len(odb.steps) - 1, frame=fi)
        fr = step.frames[fi]
        vp.odbDisplay.display.setValues(plotState=(CONTOURS_ON_DEF,))
        if var == 'MISES':
            vp.odbDisplay.setPrimaryVariable(variableLabel='S', outputPosition=INTEGRATION_POINT,
                                             refinement=(INVARIANT, 'Mises'))
        else:
            vp.odbDisplay.setPrimaryVariable(variableLabel='PEEQ', outputPosition=INTEGRATION_POINT)
        try:
            vp.odbDisplay.basicOptions.setValues(sectionResults=USE_ENVELOPE)
        except Exception as exc:
            log('  (envelope not set: %s)' % exc)
        lo, hi = LIMITS[var]
        vp.odbDisplay.contourOptions.setValues(minAutoCompute=OFF, minValue=lo, maxAutoCompute=OFF, maxValue=hi)
        try:
            vp.odbDisplay.contourOptions.setValues(showMaxLocation=OFF, showMinLocation=OFF,
                                                   contourStyle=CONTINUOUS, numIntervals=10)
        except Exception:
            pass
        vp.odbDisplay.commonOptions.setValues(deformationScaling=UNIFORM, uniformScaleFactor=scale,
                                              visibleEdges=FEATURE)
        vp.viewportAnnotationOptions.setValues(triad=OFF, title=OFF, state=OFF, compass=OFF, legend=ON,
                                               legendBox=OFF,
                                               legendFont='-*-verdana-medium-r-normal-*-*-140-*-*-p-*-*-*')
        try:
            vp.viewportAnnotationOptions.setValues(legendNumberFormat=FIXED, legendDecimalPlaces=3)
        except Exception:
            pass
        session.printOptions.setValues(vpDecorations=OFF, vpBackground=OFF, reduceColors=False)
        set_view(vp, view)
        session.printToFile(fileName=os.path.join(OUT, name), format=PNG, canvasObjects=(vp,))
        w = where_peeq(odb, fr)
        wtxt = ('largest PEEQ %.4f at x %.0f, y %.0f, z %.0f mm' % (w[0], w[1][0], w[1][1], w[1][2])) if w else 'no PEEQ'
        log('%s: %s (%s), frame %d of %d (increment %d), %s, deformation x %g | %s' %
            (name, job, path, fi, len(step.frames) - 1, fr.incrementNumber, var, scale, wtxt))
    except Exception as exc:
        log('  picture %s failed: %s' % (name, exc))
    finally:
        try:
            odb.close()
        except Exception:
            pass


log('L17 pictures - search roots: %s' % '; '.join(ROOTS))
for p in PICS:
    picture(*p)
log('done')
