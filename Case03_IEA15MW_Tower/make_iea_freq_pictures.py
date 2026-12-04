# -*- coding: utf-8 -*-
"""
IEA 15 MW - mode 1 pictures of the frequency runs (laptop, results_step4). Runs NO analysis.
v2 of the frequency part: the camera now looks at right angles to the sway (the first try looked along the
sway, so the bending could not be seen), the straight (undeformed) tower is drawn as a thin outline, and the log
says where the largest and smallest movement are (top and base check).
Writes iea_pictures_freq/*.png and log.txt.
"""
from __future__ import print_function
import os, math
from abaqus import session
from abaqusConstants import *
from caeModules import *
from driverUtils import executeOnCaeStartup
executeOnCaeStartup()

OUT = 'iea_pictures_freq'
SCALE = 8000.0       # mode shape is scaled to 1 mm at the largest point -> top sways about 8 m in the picture
FREQ = [('tower', 'results_step4/FREQ_TOWER_m075.odb'), ('monopile', 'results_step4/FREQ_MONO_m060.odb')]


def log(msg):
    print(msg)
    with open(os.path.join(OUT, 'log.txt'), 'a') as f:
        f.write(msg + '\n')


def main():
    if not os.path.exists(OUT):
        os.makedirs(OUT)
    if os.path.exists(os.path.join(OUT, 'log.txt')):
        os.remove(os.path.join(OUT, 'log.txt'))
    session.Spectrum(name='SoftBlue', colors=('#E6EEF8', '#9CC3E6', '#2F6DB5', '#0B2A5B'))
    for tag, rel in FREQ:
        if not os.path.exists(rel):
            log('skip %s (not here)' % rel)
            continue
        odb = session.openOdb(name=rel, readOnly=True)
        try:
            st = odb.steps['FREQ']
            si = list(odb.steps.keys()).index('FREQ')
            for mode in (1, 2):
                fr = st.frames[mode]
                # where is the largest and the smallest movement, and which way does it sway?
                inst = odb.rootAssembly.instances['TOWER-1']
                coords = dict((n.label, n.coordinates) for n in inst.nodes)
                big, small, u1s, u3s = None, None, 0.0, 0.0
                for v in fr.fieldOutputs['U'].getSubset(region=inst).values:
                    m = math.sqrt(v.data[0] ** 2 + v.data[1] ** 2 + v.data[2] ** 2)
                    if big is None or m > big[0]:
                        big = (m, v.nodeLabel, v.data)
                    if small is None or m < small[0]:
                        small = (m, v.nodeLabel)
                    u1s += abs(v.data[0]); u3s += abs(v.data[2])
                yb, ys = coords[big[1]][1], coords[small[1]][1]
                way = 'x (fore-aft)' if u1s > u3s else 'z (side-side)'
                log('%s mode %d: %.4f Hz, sways along %s; largest movement at y = %.1f m, smallest at y = %.1f m '
                    '(y = 0 is z = 15 m)' % (tag, mode, fr.frequency, way, yb / 1000.0, ys / 1000.0))
                vp = session.viewports[session.currentViewportName]
                vp.restore()
                vp.setValues(width=100.0, height=200.0)
                session.pngOptions.setValues(imageSize=(1000, 2000))
                vp.setValues(displayedObject=odb)
                vp.viewportAnnotationOptions.setValues(triad=OFF, title=OFF, state=OFF, compass=OFF, legend=OFF)
                session.printOptions.setValues(vpDecorations=OFF, vpBackground=OFF, reduceColors=False)
                try:
                    session.graphicsOptions.setValues(backgroundStyle=SOLID, backgroundColor='#FFFFFF')
                except Exception:
                    pass
                vp.odbDisplay.setFrame(step=si, frame=mode)
                try:
                    vp.odbDisplay.display.setValues(plotState=(UNDEFORMED, CONTOURS_ON_DEF))
                    vp.odbDisplay.superimposeOptions.setValues(visibleEdges=FREE, edgeColorFillShade='#9A9A9A',
                                                              renderStyle=WIREFRAME)
                except Exception as exc:
                    log('  (outline not drawn: %s)' % exc)
                    vp.odbDisplay.display.setValues(plotState=(CONTOURS_ON_DEF,))
                vp.odbDisplay.setPrimaryVariable(variableLabel='U', outputPosition=NODAL,
                                                 refinement=(INVARIANT, 'Magnitude'))
                vp.odbDisplay.contourOptions.setValues(spectrum='SoftBlue', contourStyle=CONTINUOUS,
                                                       minAutoCompute=OFF, minValue=0.0, maxAutoCompute=OFF,
                                                       maxValue=1.0, showMaxLocation=OFF, showMinLocation=OFF,
                                                       outsideLimitsMode=SPECTRUM)
                vp.odbDisplay.commonOptions.setValues(deformationScaling=UNIFORM, uniformScaleFactor=SCALE,
                                                      visibleEdges=FREE)
                # look at right angles to the sway, so the bending is seen from the side
                if u1s > u3s:
                    vp.view.setViewpoint(viewVector=(0.0, 0.05, 1.0), cameraUpVector=(0.0, 1.0, 0.0))
                else:
                    vp.view.setViewpoint(viewVector=(1.0, 0.05, 0.0), cameraUpVector=(0.0, 1.0, 0.0))
                vp.view.setProjection(projection=PARALLEL)
                vp.view.fitView()
                session.printToFile(fileName=os.path.join(OUT, 'iea_freq_%s_mode%d' % (tag, mode)), format=PNG,
                                    canvasObjects=(vp,))
        except Exception as exc:
            log('  FREQ %s failed: %s' % (tag, exc))
        finally:
            odb.close()
    log('Done.')


main()
