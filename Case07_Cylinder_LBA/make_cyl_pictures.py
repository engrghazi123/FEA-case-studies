# -*- coding: utf-8 -*-
"""Case 07: pictures of buckling shapes from results_cyl (no analysis). Clean style: white background,
perspective, no mesh lines, no legend. Coloured by RADIAL movement (blue = inward, red = outward), shape exaggerated
(a buckling shape has no real size). Run: double-click run_cyl_pictures_laptop.bat (abaqus cae noGUI=...).
Writes figures_raw/*.png and figures_raw/log.txt"""
from __future__ import print_function
import os
from abaqus import session
from abaqusConstants import *
from caeModules import *
from driverUtils import executeOnCaeStartup
executeOnCaeStartup()

RES, OUT = 'results_cyl', 'figures_raw'
# (job, mode number, picture name)
PICS = [('CYL_rt100_N08_SS', 1, 'cyl_rt100_SS_mode01_n9'),
        ('CYL_rt100_N08_SS', 13, 'cyl_rt100_SS_mode13_ring'),
        ('CYL_rt100_N08_CL', 1, 'cyl_rt100_CL_mode01_n9'),
        ('CYL_rt400_N08_SS', 1, 'cyl_rt400_SS_mode01_n17')]


def log(m):
    print(m)
    with open(os.path.join(OUT, 'log.txt'), 'a') as f:
        f.write(m + '\n')


def main():
    if not os.path.exists(OUT):
        os.makedirs(OUT)
    session.Spectrum(name='BlueWhiteRed', colors=('#1F4E9C', '#7FA8D8', '#F4F4F4', '#E8907A', '#B2182B'))
    vp = session.viewports[session.currentViewportName]
    vp.restore()
    vp.setValues(width=200.0, height=200.0)
    session.pngOptions.setValues(imageSize=(1600, 1600))
    session.printOptions.setValues(vpDecorations=OFF, vpBackground=OFF, reduceColors=False)
    try:
        session.graphicsOptions.setValues(backgroundStyle=SOLID, backgroundColor='#FFFFFF')
    except Exception:
        pass
    for job, mode, name in PICS:
        path = os.path.join(RES, job + '.odb')
        if not os.path.exists(path):
            log('skip %s (no odb)' % job)
            continue
        odb = session.openOdb(name=path, readOnly=True)
        try:
            vp.setValues(displayedObject=odb)
            vp.viewportAnnotationOptions.setValues(triad=OFF, title=OFF, state=OFF, compass=OFF, legend=OFF)
            ra = odb.rootAssembly
            if 'CYL_Z' not in ra.datumCsyses.keys():     # cylindrical system about the z axis: 1 = radial
                ra.DatumCsysByThreePoints(name='CYL_Z', coordSysType=CYLINDRICAL, origin=(0.0, 0.0, 0.0),
                                          point1=(1.0, 0.0, 0.0), point2=(0.0, 1.0, 0.0))
            vp.odbDisplay.setFrame(step=0, frame=mode)
            vp.odbDisplay.display.setValues(plotState=(CONTOURS_ON_DEF,))
            vp.odbDisplay.basicOptions.setValues(transformationType=USER_SPECIFIED, datumCsys=ra.datumCsyses['CYL_Z'])
            vp.odbDisplay.setPrimaryVariable(variableLabel='U', outputPosition=NODAL, refinement=(COMPONENT, 'U1'))
            vp.odbDisplay.contourOptions.setValues(spectrum='BlueWhiteRed', contourStyle=CONTINUOUS,
                                                   minAutoCompute=OFF, minValue=-1.0, maxAutoCompute=OFF, maxValue=1.0,
                                                   showMaxLocation=OFF, showMinLocation=OFF, outsideLimitsMode=SPECTRUM)
            # modes are scaled to a largest movement of 1; 25 mm on r = 1000 mm makes the waves easy to see
            vp.odbDisplay.commonOptions.setValues(deformationScaling=UNIFORM, uniformScaleFactor=25.0,
                                                  visibleEdges=FREE)
            vp.view.setViewpoint(viewVector=(1.0, 0.55, 0.35), cameraUpVector=(0.0, 0.0, 1.0))
            try:
                vp.view.setProjection(projection=PERSPECTIVE)
            except Exception:
                pass
            vp.view.fitView()
            session.printToFile(fileName=os.path.join(OUT, name), format=PNG, canvasObjects=(vp,))
            log('%s mode %d: %s' % (job, mode, odb.steps['BUCKLE'].frames[mode].description))
        except Exception as exc:
            log('  %s failed: %s' % (job, exc))
        finally:
            odb.close()
    log('Done.')


main()
