# -*- coding: utf-8 -*-
"""
L18 - model pictures from existing .odb files (no new analysis; Abaqus/CAE without the window, CAE licence only).
One case per run:  abaqus cae noGUI=make_pictures_L18.py -- C06   (later C05, C11, C07, C15, C14)
The .odb files are found below PIC_ROOT (set in the .bat: the Abaqus-Run folder on the portable drive) as
<case folder>\<result folder>\<job>.odb. Writes figures_L18\<case>\pic_*.png and figures_L18\<case>\pictures_log.txt.
"""
from __future__ import print_function
import os, sys, math
try:
    import builtins as _bi
except ImportError:
    import __builtin__ as _bi
bsum, bmax = _bi.sum, _bi.max          # Abaqus replaces sum()/max() with its field-output versions
from abaqus import session
from abaqusConstants import *
from caeModules import *
from driverUtils import executeOnCaeStartup
executeOnCaeStartup()

CASE = [a for a in sys.argv if a.startswith('C') and len(a) <= 6]
CASE = CASE[-1] if CASE else 'C06'
ROOT = os.environ.get('PIC_ROOT', '')
OUT = os.path.join('figures_L18', CASE)
if not os.path.isdir(OUT):
    os.makedirs(OUT)

# Each picture: dict(folder, job, frame ('last'|('inc', n)), var, lim, state, scale, mirror, view, target, width, name)
#   var: 'MAXP' max principal stress, 'MISES', 'PEEQ', 'U'
#   state: 'undef' (contours on the undeformed shape) or 'def'
#   view: view vector (from the target towards the camera); target None = whole model (fit)
#   mirror: (about the YZ plane x=0, about the XY plane z=0, about the XZ plane y=0) for quarter / half models
CASES = {
    # Case 06 - solid T-joint with the weld, quarter model (x >= 0, z >= 0), chord along z, brace along +y.
    # J2: D 1000 (R 500), brace d 600 (r 300); saddle at x 300, y 400, z 0; crown at x 0, y 500, z 300.
    'C06': dict(case_folder='Case06_TubularJoint_SCF', pics=[
        dict(folder='results_tjoint_solid', job='J2_b06_g12_t05', frame='last', var='MAXP', lim=(0.0, 1000.0),
             state='undef', scale=1.0, mirror=(True, True, False), view=(1.0, 0.9, 1.3), target=None, width=None,
             name='pic_C06_J2_whole_maxp'),
        dict(folder='results_tjoint_solid', job='J2_b06_g12_t05', frame='last', var='MAXP', lim=(0.0, 1000.0),
             state='undef', scale=1.0, mirror=(True, True, False), view=(1.0, 0.55, 0.25), target=(300.0, 420.0, 0.0),
             width=700.0, name='pic_C06_J2_saddle_maxp'),
        dict(folder='results_tjoint_solid', job='J2_b06_g12_t05', frame='last', var='MAXP', lim=(0.0, 1000.0),
             state='undef', scale=1.0, mirror=(True, True, False), view=(0.25, 0.55, 1.0), target=(0.0, 520.0, 300.0),
             width=700.0, name='pic_C06_J2_crown_maxp'),
        dict(folder='results_tjoint_solid', job='J8_b08_g20_t07', frame='last', var='MAXP', lim=(0.0, 2000.0),
             state='undef', scale=1.0, mirror=(True, True, False), view=(1.0, 0.9, 1.3), target=None, width=None,
             name='pic_C06_J8_whole_maxp'),
    ]),
    # Case 21 - ring-stiffened cylinder, R 4000, L 12000, axis z; z = 0 held axially, loaded end at z = 12000.
    # S23 = loaded end free (every end node its own force), S25 = loaded end kept plane (rigid bulkhead).
    'C21': dict(case_folder='S25_Case21_PlaneEnd', pics=[
        dict(folder='results_ring', job='RC_TEE_300', frame='last', var='PEEQ', lim=(0.0, 0.02), state='def',
             scale=3.0, mirror=None, view=(1.0, -1.0, 0.55), up=(0.0, 0.0, 1.0), target=None, width=None,
             name='pic_C21_S25_TEE300_dimple20_end_peeq'),
        dict(folder='results_ring', job='RC_TEE_300_A5', frame='last', var='PEEQ', lim=(0.0, 0.02), state='def',
             scale=3.0, mirror=None, view=(1.0, -1.0, 0.55), up=(0.0, 0.0, 1.0), target=None, width=None,
             name='pic_C21_S25_TEE300_dimple5_end_peeq'),
        dict(folder='results_ring', job='RC_FLAT_180x20', frame='last', var='PEEQ', lim=(0.0, 0.02), state='def',
             scale=3.0, mirror=None, view=(1.0, -1.0, 0.55), up=(0.0, 0.0, 1.0), target=None, width=None,
             name='pic_C21_S25_FLAT_dimple20_end_peeq'),
        dict(folder='results_ring', job='RC_TEE_300_L750', frame='last', var='PEEQ', lim=(0.0, 0.02), state='def',
             scale=3.0, mirror=None, view=(1.0, -1.0, 0.55), up=(0.0, 0.0, 1.0), target=None, width=None,
             name='pic_C21_S25_TEE300_L750_end_peeq'),
        dict(folder='results_ring', job='LBA_TEE_300', frame=('idx', 1), var='U', lim=(0.0, 1.0), state='def',
             scale=300.0, mirror=None, view=(1.0, -1.0, 0.55), up=(0.0, 0.0, 1.0), target=None, width=None,
             name='pic_C21_S25_TEE300_LBA_mode1'),
    ]),
    'C21old': dict(case_folder='S23_Case21_RingStiffenedCylinder', pics=[
        dict(folder='results_ring', job='RC_TEE_300', frame='last', var='PEEQ', lim=(0.0, 0.02), state='def',
             scale=3.0, mirror=None, view=(1.0, -1.0, 0.55), up=(0.0, 0.0, 1.0), target=None, width=None,
             name='pic_C21_S23_TEE300_dimple20_end_peeq'),
    ]),
}


def log(msg):
    print(msg)
    with open(os.path.join(OUT, 'pictures_log.txt'), 'a') as f:
        f.write(msg + '\n')


def find_odb(case_folder, folder, job):
    want = job.lower() + '.odb'
    for base in (os.path.join(os.path.abspath('..'), case_folder), os.path.join(ROOT, case_folder), ROOT,
                 os.path.abspath('..')):
        if not base or not os.path.isdir(base):
            continue
        for d, subs, files in os.walk(base):
            subs[:] = [s for s in subs if s.lower() not in ('_archive',) and not s.startswith('.')]
            if os.path.basename(d).lower() == folder.lower():
                for fn in files:
                    if fn.lower() == want:
                        return os.path.join(d, fn)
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
    n = len(step.frames)
    if which == 'last':
        return n - 1
    if which[0] == 'idx':
        return min(which[1], n - 1)
    best, bi = 1e9, n - 1
    for i in range(n):
        d = abs(step.frames[i].incrementNumber - which[1])
        if d < best:
            best, bi = d, i
    return bi


def field_max(fr, var):
    """largest value of the plotted variable and the node / element where it is"""
    try:
        if var == 'MAXP':
            fo = fr.fieldOutputs['S'].getScalarField(invariant=MAX_PRINCIPAL)
        elif var == 'MISES':
            fo = fr.fieldOutputs['S'].getScalarField(invariant=MISES)
        elif var == 'U':
            fo = fr.fieldOutputs['U'].getScalarField(invariant=MAGNITUDE)
        else:
            fo = fr.fieldOutputs[var]
    except Exception as exc:
        return 'no %s (%s)' % (var, str(exc)[:60])
    best, lab, inst, isnode = -1e30, None, None, False
    for v in fo.values:
        val = float(v.data)
        if val > best:
            best, inst = val, v.instance
            lab, isnode = (v.nodeLabel, True) if v.nodeLabel is not None else (v.elementLabel, False)
    try:
        if isnode:
            c = inst.getNodeFromLabel(lab).coordinates
        else:
            el = inst.getElementFromLabel(lab)
            xs = [inst.getNodeFromLabel(n).coordinates for n in el.connectivity]
            c = [bsum([float(p[i]) for p in xs]) / len(xs) for i in range(3)]
        return 'largest %s %.4g at x %.0f, y %.0f, z %.0f' % (var, best, c[0], c[1], c[2])
    except Exception:
        return 'largest %s %.4g' % (var, best)


def set_primary(vp, var):
    if var == 'MAXP':
        vp.odbDisplay.setPrimaryVariable(variableLabel='S', outputPosition=INTEGRATION_POINT,
                                         refinement=(INVARIANT, 'Max. Principal'))
    elif var == 'MISES':
        vp.odbDisplay.setPrimaryVariable(variableLabel='S', outputPosition=INTEGRATION_POINT,
                                         refinement=(INVARIANT, 'Mises'))
    elif var == 'PEEQ':
        vp.odbDisplay.setPrimaryVariable(variableLabel='PEEQ', outputPosition=INTEGRATION_POINT)
    else:
        vp.odbDisplay.setPrimaryVariable(variableLabel='U', outputPosition=NODAL, refinement=(INVARIANT, 'Magnitude'))


def set_view(vp, p):
    vp.restore()
    vp.setValues(width=200.0, height=200.0)
    session.pngOptions.setValues(imageSize=(2000, 2000))
    v = p['view']
    vp.view.setViewpoint(viewVector=v, cameraUpVector=p.get('up', (0.0, 1.0, 0.0)))
    vp.view.fitView()
    if p['target'] is not None:
        try:
            n = math.sqrt(v[0] * v[0] + v[1] * v[1] + v[2] * v[2])
            t = p['target']
            pos = (t[0] + 1.0e6 * v[0] / n, t[1] + 1.0e6 * v[1] / n, t[2] + 1.0e6 * v[2] / n)
            vp.view.setValues(projection=PARALLEL, cameraPosition=pos, cameraTarget=t,
                              cameraUpVector=p.get('up', (0.0, 1.0, 0.0)), width=p['width'], height=p['width'])
        except Exception as exc:
            log('  (close-up not set, whole model shown: %s)' % exc)
    else:
        try:
            vp.view.zoom(zoomFactor=0.9)
            vp.view.pan(xFraction=0.10, yFraction=0.0)
        except Exception:
            pass


def picture(case_folder, p):
    path = find_odb(case_folder, p['folder'], p['job'])
    if path is None:
        log('MISSING %s\\%s\\%s.odb (below %s)' % (case_folder, p['folder'], p['job'], ROOT))
        return
    odb = open_odb(path)
    try:
        vp = session.viewports[session.currentViewportName]
        vp.setValues(displayedObject=odb)
        step = odb.steps[list(odb.steps.keys())[-1]]
        fi = frame_index(step, p['frame'])
        vp.odbDisplay.setFrame(step=len(odb.steps) - 1, frame=fi)
        fr = step.frames[fi]
        vp.odbDisplay.display.setValues(plotState=(CONTOURS_ON_UNDEF,) if p['state'] == 'undef' else (CONTOURS_ON_DEF,))
        set_primary(vp, p['var'])
        try:
            vp.odbDisplay.basicOptions.setValues(sectionResults=USE_ENVELOPE)
        except Exception:
            pass
        m = p.get('mirror')
        if m:
            try:
                vp.odbDisplay.basicOptions.setValues(mirrorAboutYzPlane=m[0], mirrorAboutXyPlane=m[1],
                                                     mirrorAboutXzPlane=m[2])
            except Exception as exc:
                log('  (mirror not set: %s)' % exc)
        lo, hi = p['lim']
        vp.odbDisplay.contourOptions.setValues(minAutoCompute=OFF, minValue=lo, maxAutoCompute=OFF, maxValue=hi)
        try:
            vp.odbDisplay.contourOptions.setValues(showMaxLocation=OFF, showMinLocation=OFF,
                                                   contourStyle=CONTINUOUS, numIntervals=10)
        except Exception:
            pass
        vp.odbDisplay.commonOptions.setValues(deformationScaling=UNIFORM, uniformScaleFactor=p['scale'],
                                              visibleEdges=FEATURE)
        vp.viewportAnnotationOptions.setValues(triad=OFF, title=OFF, state=OFF, compass=OFF, legend=ON, legendBox=OFF,
                                               legendFont='-*-verdana-medium-r-normal-*-*-140-*-*-p-*-*-*')
        try:
            vp.viewportAnnotationOptions.setValues(legendNumberFormat=FIXED,
                                                   legendDecimalPlaces=(3 if p['var'] == 'PEEQ' else 0))
        except Exception:
            pass
        session.printOptions.setValues(vpDecorations=OFF, vpBackground=OFF, reduceColors=False)
        set_view(vp, p)
        session.printToFile(fileName=os.path.join(OUT, p['name']), format=PNG, canvasObjects=(vp,))
        log('%s: %s, frame %d of %d (increment %d), %s %s, scale %g | %s' %
            (p['name'], p['job'], fi, len(step.frames) - 1, fr.incrementNumber, p['var'], p['lim'], p['scale'],
             field_max(fr, p['var'])))
    except Exception as exc:
        log('  picture %s failed: %s' % (p['name'], exc))
    finally:
        try:
            vp.odbDisplay.basicOptions.setValues(mirrorAboutYzPlane=False, mirrorAboutXyPlane=False,
                                                 mirrorAboutXzPlane=False)
        except Exception:
            pass
        try:
            odb.close()
        except Exception:
            pass


c = CASES[CASE]
log('L18 %s - root %s' % (CASE, ROOT))
for p in c['pics']:
    picture(c['case_folder'], p)
log('done')
