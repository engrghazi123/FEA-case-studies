# -*- coding: utf-8 -*-
"""
IEA 15 MW tower - pictures (and frames for short videos) from the existing result files. Runs NO analysis.
Same clean style as the 8 MW tower pictures: white background, perspective, no mesh lines, no legend.

What it makes (each part is skipped if its .odb is not in this folder, so the same script can run on the server
AND on your PC):
  1. Buckling shapes, coloured by RADIAL movement (blue = inward, red = outward):
       harsh load   : results_step1/LBA2_m075_sub.odb  (buckle at z = 120 m)
       spread wind  : results_step3/LBA_DIST.odb        (buckle at z = 106 m)
     -> whole tower + close-up of the buckle, same camera for both, so the move of the weak spot is visible.
  2. Nonlinear runs with a class A dent, coloured by PLASTIC STRAIN (grey = elastic, yellow-red = yielded),
     TRUE shape (no exaggeration), every saved frame, fixed camera and fixed colour scale (frames for a video):
       harsh load   : results_step2/GMNIA_M1_pA.odb
       spread wind  : results_step3/GMNIA_M1_pA_DISTr.odb
  3. Natural frequencies (only where results_step4 exists, i.e. on your PC): mode 1 of the tower alone and of
     tower + monopile, coloured by displacement, mode shape scaled so the top sways about 8 m (shape only, not a real size).
Writes: iea_pictures/*.png, iea_pictures/frames_<run>.csv (frame, increment, load factor), iea_pictures/log.txt
Run: double-click run_iea_pictures.bat in the Case03_IEA15MW_Tower folder.
"""
from __future__ import print_function
import os
from abaqus import session
from abaqusConstants import *
from caeModules import *
from driverUtils import executeOnCaeStartup
executeOnCaeStartup()
import displayGroupOdbToolset as dgo

OUT = 'iea_pictures_v4'      # v3: values beyond the colour limits get the end colour (not light grey)
PEEQ_MAX = 0.002                        # v2: 0.02 hid the yielding (at the peak the strain is still small)
FY = 345.0                              # MPa, yield stress used in the runs
LBA_LIMIT = {'harsh': 0.8, 'wind': 0.3}  # v2: the wind mode is one sharp dimple, a lower limit shows its full size
H_TOP = 129386.0                        # mm, tower height above its base (y = 0 at z = 15 m)
F_TOP = 2.8e6                           # N
# sections: S07 93-106 m, S08 106-119 m, S09 119-132 m, S10 132-144 m
CLOSE = {'harsh': ('S08', 'S09', 'S10'), 'wind': ('S07', 'S08', 'S09')}
LBA = [('wind', 'results_step5/LBA_DIST_m100.odb')]   # v4: finer-mesh check of the spread-wind buckling shape
NL = [('harsh', 'results_step5/GMNIA_M1_pA_v.odb'), ('wind', 'results_step5/GMNIA_M1_pA_DISTv.odb')]   # v4: video runs
FREQ = []


def log(msg):
    print(msg)
    with open(os.path.join(OUT, 'log.txt'), 'a') as f:
        f.write(msg + '\n')


def open_odb(path):
    try:
        return session.openOdb(name=path, readOnly=True)
    except Exception as exc:
        new = os.path.join(OUT, '_upgraded_' + os.path.basename(path))
        if not os.path.exists(new):
            log('  upgrading %s (%s)' % (path, str(exc)[:80]))
            session.upgradeOdb(existingOdbPath=path, upgradedOdbPath=new)
        return session.openOdb(name=new, readOnly=True)


def spectra():
    session.Spectrum(name='HotSteel', colors=('#C8C8C8', '#FFD37A', '#F59A2E', '#E0411F', '#7A0A0A'))
    session.Spectrum(name='BlueWhiteRed', colors=('#1F4E9C', '#7FA8D8', '#F4F4F4', '#E8907A', '#B2182B'))
    session.Spectrum(name='SoftBlue', colors=('#E6EEF8', '#9CC3E6', '#2F6DB5', '#0B2A5B'))


def viewport(odb, square):
    vp = session.viewports[session.currentViewportName]
    vp.restore()
    if square:
        vp.setValues(width=200.0, height=200.0)
        session.pngOptions.setValues(imageSize=(1600, 1600))
    else:
        vp.setValues(width=80.0, height=200.0)
        session.pngOptions.setValues(imageSize=(800, 2000))
    vp.setValues(displayedObject=odb)
    vp.viewportAnnotationOptions.setValues(triad=OFF, title=OFF, state=OFF, compass=OFF, legend=OFF)
    session.printOptions.setValues(vpDecorations=OFF, vpBackground=OFF, reduceColors=False)
    try:
        session.graphicsOptions.setValues(backgroundStyle=SOLID, backgroundColor='#FFFFFF')
    except Exception:
        pass
    return vp


def show(vp, odb, sections):
    try:
        if sections:
            inst = odb.rootAssembly.instances['TOWER-1']
            names = tuple(['TOWER-1.' + k for k in sections if k in inst.elementSets.keys()])
            leaf = dgo.LeafFromElementSets(elementSets=names)
        else:
            leaf = dgo.LeafFromPartInstance(partInstanceName=('TOWER-1',))
        vp.odbDisplay.displayGroup.replace(leaf=leaf)
    except Exception as exc:
        log('  (display group not set: %s)' % exc)


def camera(vp, view):
    # the load pushes the tower towards +x, so the compressed side (where it buckles) faces +x
    if view == 'front':
        vp.view.setViewpoint(viewVector=(1.0, 0.25, 0.45), cameraUpVector=(0.0, 1.0, 0.0))
    else:
        vp.view.setViewpoint(viewVector=(1.0, 0.15, 0.0), cameraUpVector=(0.0, 1.0, 0.0))
    try:
        vp.view.setProjection(projection=PERSPECTIVE)
    except Exception:
        pass
    vp.view.fitView()


def save(vp, name):
    session.printToFile(fileName=os.path.join(OUT, name), format=PNG, canvasObjects=(vp,))


def radial(vp, odb, limit, scale):
    vp.odbDisplay.display.setValues(plotState=(CONTOURS_ON_DEF,))
    ra = odb.rootAssembly
    if 'CYL_Y' not in ra.datumCsyses.keys():
        ra.DatumCsysByThreePoints(name='CYL_Y', coordSysType=CYLINDRICAL, origin=(0.0, 0.0, 0.0),
                                  point1=(1.0, 0.0, 0.0), point2=(0.0, 0.0, -1.0))
    vp.odbDisplay.basicOptions.setValues(transformationType=USER_SPECIFIED, datumCsys=ra.datumCsyses['CYL_Y'])
    vp.odbDisplay.setPrimaryVariable(variableLabel='U', outputPosition=NODAL, refinement=(COMPONENT, 'U1'))
    vp.odbDisplay.contourOptions.setValues(spectrum='BlueWhiteRed', contourStyle=CONTINUOUS,
                                           minAutoCompute=OFF, minValue=-limit, maxAutoCompute=OFF, maxValue=limit,
                                           showMaxLocation=OFF, showMinLocation=OFF, outsideLimitsMode=SPECTRUM)
    vp.odbDisplay.commonOptions.setValues(deformationScaling=UNIFORM, uniformScaleFactor=scale, visibleEdges=FREE)


def peeq(vp, var):
    vp.odbDisplay.display.setValues(plotState=(CONTOURS_ON_DEF,))
    if var == 'mises':           # von Mises stress, grey = 0, dark red = yield stress
        vp.odbDisplay.setPrimaryVariable(variableLabel='S', outputPosition=INTEGRATION_POINT,
                                         refinement=(INVARIANT, 'Mises'))
        top = FY
    else:
        vp.odbDisplay.setPrimaryVariable(variableLabel='PEEQ', outputPosition=INTEGRATION_POINT)
        top = PEEQ_MAX
    vp.odbDisplay.contourOptions.setValues(spectrum='HotSteel', contourStyle=CONTINUOUS,
                                           minAutoCompute=OFF, minValue=0.0, maxAutoCompute=OFF, maxValue=top,
                                           showMaxLocation=OFF, showMinLocation=OFF, outsideLimitsMode=SPECTRUM)
    vp.odbDisplay.commonOptions.setValues(deformationScaling=UNIFORM, uniformScaleFactor=1.0, visibleEdges=FREE)


def mode_frame(odb, step):
    for i, fr in enumerate(odb.steps[step].frames):
        if 'Mode' in fr.description or 'EigenValue' in fr.description:
            return i
    return 1


def lba_pictures():
    for tag, rel in LBA:
        if not os.path.exists(rel):
            log('skip %s (not here)' % rel)
            continue
        odb = open_odb(rel)
        try:
            st = list(odb.steps.keys())[-1]
            si, fi = list(odb.steps.keys()).index(st), mode_frame(odb, st)
            for square, secs, view, scale, kind in [(False, None, 'front', 1000.0, 'whole'),
                                                    (True, CLOSE[tag], 'front', 600.0, 'close'),
                                                    (True, CLOSE[tag], 'side', 600.0, 'side')]:
                vp = viewport(odb, square)
                vp.odbDisplay.setFrame(step=si, frame=fi)
                show(vp, odb, secs)
                radial(vp, odb, LBA_LIMIT[tag], scale)
                camera(vp, view)
                save(vp, 'iea_lba_%s_m100_%s' % (tag, kind))
            log('LBA %s: mode frame %d of step %s, pictures done' % (tag, fi, st))
        except Exception as exc:
            log('  LBA %s failed: %s' % (tag, exc))
        finally:
            odb.close()


def nl_pictures():
    for tag, rel in NL:
        if not os.path.exists(rel):
            log('skip %s (not here)' % rel)
            continue
        odb = open_odb(rel)
        try:
            step = odb.steps['RIKS']
            si = list(odb.steps.keys()).index('RIKS')
            lpf = {}                       # load factor per increment, from the curve file written by the run
            curve = os.path.join(os.path.dirname(rel), 'curve_%s.csv' % os.path.basename(rel)[:-4])
            if os.path.exists(curve):
                for line in open(curve).read().splitlines()[1:]:
                    parts = line.split(',')
                    if len(parts) >= 2:
                        lpf[int(parts[0])] = float(parts[1])
            nfr = len(step.frames)
            with open(os.path.join(OUT, 'frames_%s.csv' % tag), 'w') as f:
                f.write('frame,increment,LPF\n')
                for k in range(nfr):
                    inc = step.frames[k].incrementNumber
                    f.write('%d,%d,%.5f\n' % (k, inc, lpf.get(inc, float('nan'))))
            for var in ('mises', 'peeq'):
                for square, secs, view, kind in [(False, None, 'front', 'whole'), (True, CLOSE[tag], 'front', 'close')]:
                    vp = viewport(odb, square)
                    vp.odbDisplay.setFrame(step=si, frame=0)
                    show(vp, odb, secs)
                    peeq(vp, var)
                    camera(vp, view)               # camera fixed from frame 0 on
                    for k in range(nfr):
                        vp.odbDisplay.setFrame(step=si, frame=k)
                        save(vp, 'iea_gmnia_%s_%s_%s_f%03d' % (tag, var, kind, k))
            log('GMNIA %s: %d frames x 2 views x 2 colourings done' % (tag, nfr))
        except Exception as exc:
            log('  GMNIA %s failed: %s' % (tag, exc))
        finally:
            odb.close()


def freq_pictures():
    for tag, rel in FREQ:
        if not os.path.exists(rel):
            log('skip %s (not here)' % rel)
            continue
        odb = open_odb(rel)
        try:
            st = odb.steps['FREQ']
            si = list(odb.steps.keys()).index('FREQ')
            vp = viewport(odb, False)
            vp.odbDisplay.setFrame(step=si, frame=1)
            show(vp, odb, None)
            vp.odbDisplay.display.setValues(plotState=(CONTOURS_ON_DEF,))
            vp.odbDisplay.setPrimaryVariable(variableLabel='U', outputPosition=NODAL, refinement=(INVARIANT, 'Magnitude'))
            vp.odbDisplay.contourOptions.setValues(spectrum='SoftBlue', contourStyle=CONTINUOUS,
                                                   minAutoCompute=ON, maxAutoCompute=ON,
                                                   showMaxLocation=OFF, showMinLocation=OFF, outsideLimitsMode=SPECTRUM)
            vp.odbDisplay.commonOptions.setValues(deformationScaling=UNIFORM, uniformScaleFactor=8000.0,
                                                  visibleEdges=FREE)
            camera(vp, 'side')
            save(vp, 'iea_freq_%s_mode1' % tag)
            log('FREQ %s: mode 1 (%.4f Hz) picture done' % (tag, st.frames[1].frequency))
        except Exception as exc:
            log('  FREQ %s failed: %s' % (tag, exc))
        finally:
            odb.close()


def main():
    if not os.path.exists(OUT):
        os.makedirs(OUT)
    if os.path.exists(os.path.join(OUT, 'log.txt')):
        os.remove(os.path.join(OUT, 'log.txt'))
    log('IEA 15 MW - pictures')
    spectra()
    lba_pictures()
    nl_pictures()
    freq_pictures()
    log('Done. Files in %s' % os.path.abspath(OUT))


main()
