# -*- coding: utf-8 -*-
"""
Case 01 - clean pictures for the report / LinkedIn.
Opens the finest-mesh result, mirrors the quarter model to the full plate,
hides the Abaqus title/state blocks and saves two large PNG pictures:
  results/case01_S22_full_plate.png   full plate, stress S22 (along the load)
  results/case01_S22_hole_zoom.png    zoom on the hole with the mesh lines

HOW TO RUN (inside the case folder, after the mesh study):
    abaqus cae noGUI=make_pictures.py        (or double-click run_pictures.bat)
"""
from __future__ import print_function
import glob
from abaqus import session
from abaqusConstants import *
from caeModules import *


def safe(label, fn):
    try:
        fn()
    except Exception as exc:
        print('  (skipped: %s - %s)' % (label, exc))


odbs = sorted(glob.glob('results/PlateHole_*_m*.odb'))
if not odbs:
    raise RuntimeError('No result files found in results/ - run the mesh study first.')
odb_name = odbs[-1]                      # finest mesh = last run
print('Using', odb_name)
odb = session.openOdb(name=odb_name, readOnly=True)

vp = session.viewports[session.currentViewportName]
safe('viewport size', lambda: vp.setValues(width=320, height=200))
vp.setValues(displayedObject=odb)
od = vp.odbDisplay

# Full plate from the quarter model (two mirror planes)
safe('mirror', lambda: od.basicOptions.setValues(mirrorAboutXzPlane=True, mirrorAboutYzPlane=True))
od.display.setValues(plotState=(CONTOURS_ON_UNDEF,))
od.setPrimaryVariable(variableLabel='S', outputPosition=INTEGRATION_POINT,
                      refinement=(COMPONENT, 'S22'))
safe('contour intervals', lambda: od.contourOptions.setValues(numIntervals=12))

# Clean picture: no title, no state block, no compass; keep the legend and axes triad off
safe('annotations', lambda: vp.viewportAnnotationOptions.setValues(
    triad=OFF, title=OFF, state=OFF, compass=OFF, legend=ON, legendBox=OFF))
safe('legend font', lambda: vp.viewportAnnotationOptions.setValues(
    legendFont='-*-verdana-medium-r-normal-*-*-140-*-*-p-*-*-*'))
safe('print options', lambda: session.printOptions.setValues(vpDecorations=OFF, reduceColors=False))
safe('png size', lambda: session.pngOptions.setValues(imageSize=(2400, 1500)))

# 1) Full plate, only outline edges
safe('edges feature', lambda: od.commonOptions.setValues(visibleEdges=FEATURE))
vp.view.fitView()
session.printToFile(fileName='results/case01_S22_full_plate', format=PNG, canvasObjects=(vp,))
print('saved results/case01_S22_full_plate.png')

# 2) Zoom on the hole, with mesh lines
safe('edges all', lambda: od.commonOptions.setValues(visibleEdges=ALL))
def zoom_hole():
    vp.view.fitView()
    vp.view.setValues(cameraTarget=(0.0, 0.0, 0.0), cameraPosition=(0.0, 0.0, 1000.0),
                      width=70.0, height=44.0, viewOffsetX=0.0, viewOffsetY=0.0)
safe('zoom', zoom_hole)
session.printToFile(fileName='results/case01_S22_hole_zoom', format=PNG, canvasObjects=(vp,))
print('saved results/case01_S22_hole_zoom.png')

odb.close()
print('Done.')
