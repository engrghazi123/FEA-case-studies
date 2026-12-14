# -*- coding: utf-8 -*-
"""
Pictures from the Abaqus result files (.odb) of Cases 19, 20 and 21 - no new analysis, only an Abaqus/CAE licence.
Run from the case folder (the .bat files do this):
    abaqus cae noGUI=make_pictures.py -- S20      (Case 19, mode shapes of the tower + monopile)
    abaqus cae noGUI=make_pictures.py -- S22      (Case 20, stiffened panel at the peak and after collapse)
    abaqus cae noGUI=make_pictures.py -- S23      (Case 21, ring-stiffened cylinder: buckle shape and collapse)
The .odb files are looked for in the result folder of the case and in the folder that came back from the server.
Odb files from another Abaqus version are upgraded into a copy (the originals are not changed).
Writes figures/pic_<...>.png and figures/pictures_log.txt.
"""
from __future__ import print_function
import os
import sys
from abaqus import session
from abaqusConstants import *
from caeModules import *
from driverUtils import executeOnCaeStartup
executeOnCaeStartup()

OUT = 'figures'
CASE = [a for a in sys.argv if a in ('S20', 'S22', 'S23')]
CASE = CASE[0] if CASE else 'S22'
SEARCH = {'S20': ['results_soil', '../S20_Case19_IEA15MW_SoilSprings/results_soil',
                  '../S20b_Case19_WaterRuns/results_soil'],
          'S22': ['results_panel', '../S22_Case20_StiffenedPanel/results_panel'],
          'S23': ['results_ring', '../S23_Case21_RingStiffenedCylinder/results_ring',
                  '../S24_Case21_OvalAndSmallDimple/results_ring']}[CASE]

# (job, which frame, variable, deformation scale, view, file name)
#   which: 'peak' = frame nearest to the increment of the peak load (Riks), 'last', 'mode1'
#   (Case 22 has no pictures: the swept axisymmetric view does not work without the window; its charts show the wall)
PICS = {
    'S22': [
        ('SP_P1_T250_t15_BS', ('peak', 34), 'MISES', 10.0, 'panel', 'pic_S22_P1_BS_peak_mises'),
        ('SP_P1_T250_t15_BS', ('last', 0), 'PEEQ', 3.0, 'panel', 'pic_S22_P1_BS_after_peeq'),
        ('SP_P2_T250_t11_BS', ('peak', 31), 'MISES', 10.0, 'panel', 'pic_S22_P2_BS_peak_mises'),
        ('SP_P2_T250_t11_BS', ('last', 0), 'PEEQ', 3.0, 'panel', 'pic_S22_P2_BS_after_peeq'),
        ('SP_P3_FB200_t15_BS', ('last', 0), 'PEEQ', 3.0, 'panel', 'pic_S22_P3_BS_after_peeq'),
        ('SP_P4_T250_t15_L4500_BS', ('last', 0), 'PEEQ', 3.0, 'panel', 'pic_S22_P4_BS_after_peeq'),
    ],
    'S23': [
        ('LBA_TEE_300', ('mode1', 0), 'U', 300.0, 'cyl', 'pic_S23_TEE300_LBA_mode1'),
        ('RC_TEE_300_A5', ('last', 0), 'PEEQ', 3.0, 'cyl', 'pic_S23_TEE300_dimple5_after_peeq'),
        ('RC_FLAT_180x20', ('last', 0), 'PEEQ', 3.0, 'cyl', 'pic_S23_FLAT_dimple20_after_peeq'),
        ('RC_TEE_300_L750', ('last', 0), 'PEEQ', 3.0, 'cyl', 'pic_S23_TEE300_L750_after_peeq'),
    ],
    'S20': [
        ('SOIL_NREL', ('mode1', 0), 'U', 15000.0, 'tower', 'pic_S20_NREL_mode1'),
        ('SOIL_PY38', ('mode1', 0), 'U', 15000.0, 'tower', 'pic_S20_PY38_mode1'),
        ('SOIL_PY35', ('mode1', 0), 'U', 15000.0, 'tower', 'pic_S20_PY35_mode1'),
    ],
}[CASE]
LIMITS = {'MISES': (0.0, 355.0), 'PEEQ': (0.0, 0.02), 'S33': (-300.0, 1000.0), 'U': None}


def log(msg):
    print(msg)
    with open(os.path.join(OUT, 'pictures_log.txt'), 'a') as f:
        f.write(msg + '\n')


def find_odb(job):
    for d in SEARCH:
        p = os.path.join(d, job + '.odb')
        if os.path.exists(p):
            return p
    return None


def open_odb(path):
    try:
        return session.openOdb(name=path, readOnly=True)
    except Exception as exc:
        new = os.path.join(OUT, '_upgraded_' + os.path.basename(path))
        if not os.path.exists(new):
            log('  upgrading %s for this Abaqus version (%s)' % (path, str(exc)[:80]))
            session.upgradeOdb(existingOdbPath=path, upgradedOdbPath=new)
        return session.openOdb(name=new, readOnly=True)


def frame_index(step, which):
    kind, val = which
    frames = step.frames
    n = len(frames)
    if kind == 'last':
        return n - 1
    if kind == 'mode1':
        for i in range(n):
            if 'Mode' in frames[i].description and frames[i].mode == 1:
                return i
        return 1 if n > 1 else 0
    if kind == 'peak':
        best, bi = 1e9, n - 1
        for i in range(n):
            d = abs(frames[i].incrementNumber - val)
            if d < best:
                best, bi = d, i
        return bi
    best, bi = 1e9, n - 1                      # 'time'
    for i in range(n):
        d = abs(frames[i].frameValue - val)
        if d < best:
            best, bi = d, i
    return bi


def picture(job, which, var, scale, view, name):
    path = find_odb(job)
    if path is None:
        log('missing %s.odb (looked in %s)' % (job, ', '.join(SEARCH)))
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
        if view == 'ring':                    # axisymmetric strip swept around the pipe axis
            vp.odbDisplay.basicOptions.setValues(sweepArs=ON, sweepStartAngleArs=0.0, sweepEndAngleArs=360.0,
                                                 numSweepSegmentsArs=90)
        if view == 'tower':
            vp.odbDisplay.display.setValues(plotState=(UNDEFORMED, CONTOURS_ON_DEF))
            try:
                vp.odbDisplay.superimposeOptions.setValues(visibleEdges=FEATURE, renderStyle=WIREFRAME)
            except Exception:
                pass
        else:
            vp.odbDisplay.display.setValues(plotState=(CONTOURS_ON_DEF,))
        if var == 'MISES':
            vp.odbDisplay.setPrimaryVariable(variableLabel='S', outputPosition=INTEGRATION_POINT,
                                             refinement=(INVARIANT, 'Mises'))
        elif var == 'PEEQ':
            vp.odbDisplay.setPrimaryVariable(variableLabel='PEEQ', outputPosition=INTEGRATION_POINT)
        elif var == 'S33':
            vp.odbDisplay.setPrimaryVariable(variableLabel='S', outputPosition=ELEMENT_NODAL,
                                             refinement=(COMPONENT, 'S33'))
        else:
            vp.odbDisplay.setPrimaryVariable(variableLabel='U', outputPosition=NODAL,
                                             refinement=(INVARIANT, 'Magnitude'))
        try:                                  # shells: largest value through the thickness
            vp.odbDisplay.basicOptions.setValues(sectionResults=USE_ENVELOPE)
        except Exception as exc:
            log('  (envelope through the thickness not set: %s)' % exc)
        lim = LIMITS[var]
        if lim:
            vp.odbDisplay.contourOptions.setValues(minAutoCompute=OFF, minValue=lim[0],
                                                   maxAutoCompute=OFF, maxValue=lim[1])
        try:
            vp.odbDisplay.contourOptions.setValues(showMaxLocation=OFF, showMinLocation=OFF,
                                                   contourStyle=CONTINUOUS)
        except Exception:
            pass
        vp.odbDisplay.commonOptions.setValues(deformationScaling=UNIFORM, uniformScaleFactor=scale,
                                              visibleEdges=FEATURE)
        vp.viewportAnnotationOptions.setValues(triad=OFF, title=OFF, state=OFF, compass=OFF,
                                               legend=(var != 'U'), legendBox=OFF, legendFont=
                                               '-*-verdana-medium-r-normal-*-*-140-*-*-p-*-*-*')
        try:
            vp.viewportAnnotationOptions.setValues(legendNumberFormat=FIXED,
                                                   legendDecimalPlaces=(3 if var == 'PEEQ' else 0))
        except Exception:
            pass
        try:
            vp.odbDisplay.contourOptions.setValues(numIntervals=10)
        except Exception:
            pass
        session.printOptions.setValues(vpDecorations=OFF, vpBackground=OFF, reduceColors=False)
        vp.restore()
        if view == 'tower':
            vp.setValues(width=100.0, height=220.0)
            session.pngOptions.setValues(imageSize=(1000, 2200))
            vp.view.setViewpoint(viewVector=(0.0, -1.0, 0.0), cameraUpVector=(0.0, 0.0, 1.0))
        elif view == 'cyl':
            vp.setValues(width=200.0, height=200.0)
            session.pngOptions.setValues(imageSize=(1800, 1800))
            vp.view.setViewpoint(viewVector=(1.0, -1.0, 0.55), cameraUpVector=(0.0, 0.0, 1.0))
        elif view == 'ring':
            vp.setValues(width=200.0, height=200.0)
            session.pngOptions.setValues(imageSize=(1600, 1600))
            vp.view.setViewpoint(viewVector=(0.0, 1.0, 0.0), cameraUpVector=(0.0, 0.0, 1.0))
        else:
            vp.setValues(width=280.0, height=150.0)
            session.pngOptions.setValues(imageSize=(2800, 1500))
            vp.view.setViewpoint(viewVector=(-0.55, -1.0, 0.75), cameraUpVector=(0.0, 0.0, 1.0))
        vp.view.fitView()
        if view == 'panel':                   # move the model to the right, away from the legend
            try:
                vp.view.zoom(zoomFactor=0.9)
                vp.view.pan(xFraction=0.10, yFraction=0.0)
            except Exception as exc:
                log('  (pan not done: %s)' % exc)
        session.printToFile(fileName=os.path.join(OUT, name), format=PNG, canvasObjects=(vp,))
        log('%s: %s, frame %d of %d (increment %d, value %.4g), %s, deformation x %g' %
            (name, job, fi, len(step.frames) - 1, fr.incrementNumber, fr.frameValue, var, scale))
    except Exception as exc:
        log('  picture %s failed: %s' % (name, exc))
    finally:
        try:
            if view == 'ring':
                vp.odbDisplay.basicOptions.setValues(sweepArs=OFF)
        except Exception:
            pass
        odb.close()


if not os.path.exists(OUT):
    os.makedirs(OUT)
log('pictures for %s, Abaqus/CAE noGUI' % CASE)
for p in PICS:
    picture(*p)
log('Done.')
