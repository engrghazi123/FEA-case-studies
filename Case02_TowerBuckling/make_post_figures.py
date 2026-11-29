# -*- coding: utf-8 -*-
"""
8-MW tower benchmark - clean pictures and load-deflection curves for the report and LinkedIn.
Reads existing result files; runs no new analysis (only an Abaqus/CAE licence is needed).

Put this script and run_post_figures.bat in the folder that holds the result files and double-click the .bat.
Needs:  results_2024\\LBA_m100_LC1.odb  and  results_step2\\<job>.odb  (or the same .odb files directly in this folder).
Works with any Abaqus version: odb files from an older version are upgraded into a copy (the originals are not changed).
Writes: post_figures\\*.png   (clean pictures: no legend, no labels, white background)
        post_figures\\curve_<job>.csv  (step, load factor LPF, top deflection U1 in mm)
"""
from __future__ import print_function
import os
from abaqus import session
from abaqusConstants import *
from caeModules import *
from driverUtils import executeOnCaeStartup
executeOnCaeStartup()
import displayGroupOdbToolset as dgo

OUT = 'post_figures'
Q = {'LC1': 1.76e6, 'LC2': 1.60e6}         # top horizontal force (N): LPF = -RF1 / Q
NL_JOBS = ['MNA_LC1', 'GMNA_LC1', 'GMNIA_LC1_pA', 'GMNIA_LC1_mA', 'GMNIA_LC1_pB',
           'GMNIA_LC1_pC', 'MNA_LC2', 'GMNA_LC2', 'GMNIA_LC2_pA']
CLOSE = ('S110', 'S111', 'S112', 'S113')     # strakes around the critical buckle (y = 4-13 m)
PICS = [  # (odb, step, which frame, deformation scale, view, file name, strakes shown (None = whole tower))
    ('results_2024/LBA_m100_LC1.odb', 'LBA', 'mode1', 400.0, 'iso', 'lba_LC1_mode1_iso', None),
    ('results_2024/LBA_m100_LC1.odb', 'LBA', 'mode1', 300.0, 'iso', 'lba_LC1_mode1_close_iso', CLOSE),
    ('results_2024/LBA_m100_LC1.odb', 'LBA', 'mode1', 300.0, 'side', 'lba_LC1_mode1_close_side', CLOSE),
    ('results_step2/GMNA_LC1.odb', 'RIKS', 'peak', 1.0, 'iso', 'gmna_LC1_peak', None),
    ('results_step2/GMNIA_LC1_pC.odb', 'RIKS', 'peak', 1.0, 'iso', 'gmnia_LC1_C_peak', None),
    ('results_step2/GMNIA_LC1_pA.odb', 'RIKS', 'last', 1.0, 'iso', 'gmnia_LC1_A_after', None),
    ('results_step2/GMNIA_LC1_pC.odb', 'RIKS', 'last', 1.0, 'iso', 'gmnia_LC1_C_after', None),
    ('results_step2/GMNIA_LC1_pC.odb', 'RIKS', 'last', 1.0, 'iso', 'gmnia_LC1_C_after_close_iso', CLOSE),
    ('results_step2/GMNIA_LC1_pC.odb', 'RIKS', 'last', 1.0, 'side', 'gmnia_LC1_C_after_close_side', CLOSE),
]


def find_odb(rel):
    """Look for an odb in the given sub-folder, or in the current folder."""
    for p in (rel, os.path.basename(rel)):
        if os.path.exists(p):
            return p
    return None


def open_odb(path):
    """Open read-only; if the file is from an older Abaqus version, make an upgraded copy first."""
    try:
        return session.openOdb(name=path, readOnly=True)
    except Exception as exc:
        new = os.path.join(OUT, '_upgraded_' + os.path.basename(path))
        if not os.path.exists(new):
            log('  upgrading %s for this Abaqus version (%s)' % (path, str(exc)[:80]))
            session.upgradeOdb(existingOdbPath=path, upgradedOdbPath=new)
        return session.openOdb(name=new, readOnly=True)


def log(msg):
    print(msg)
    with open(os.path.join(OUT, 'post_figures_log.txt'), 'a') as f:
        f.write(msg + '\n')


def curve(job):
    path = find_odb(os.path.join('results_step2', job + '.odb'))
    if path is None:
        log('missing %s.odb' % job)
        return None
    lc = 'LC2' if 'LC2' in job else 'LC1'
    odb = open_odb(path)
    lpf, u1 = [], []
    try:
        step = odb.steps['RIKS']
        for key in step.historyRegions.keys():
            hr = step.historyRegions[key]
            if 'RF1' in hr.historyOutputs.keys():
                lpf = [-d[1] / Q[lc] for d in hr.historyOutputs['RF1'].data]
            if 'U1' in hr.historyOutputs.keys():
                u1 = [d[1] for d in hr.historyOutputs['U1'].data]
    finally:
        odb.close()
    n = min(len(lpf), len(u1)) if u1 else len(lpf)
    with open(os.path.join(OUT, 'curve_%s.csv' % job), 'w') as f:
        f.write('step,LPF,U1_top_mm\n')
        for i in range(n):
            f.write('%d,%.5f,%s\n' % (i, lpf[i], ('%.3f' % u1[i]) if u1 else ''))
    k = lpf.index(max(lpf)) if lpf else -1
    log('%s: %d points, max LPF %.4f at step %d' % (job, n, max(lpf) if lpf else 0.0, k))
    return k


def frame_index(odb, step_name, which, peak_step):
    frames = odb.steps[step_name].frames
    if which == 'last':
        return len(frames) - 1
    if which == 'mode1':
        for i, fr in enumerate(frames):
            if 'EigenValue' in fr.description or 'Mode' in fr.description:
                return i
        return 1
    # 'peak': frame whose increment number is closest to the peak step
    best, bi = 1e9, len(frames) - 1
    for i, fr in enumerate(frames):
        d = abs(fr.incrementNumber - peak_step)
        if d < best:
            best, bi = d, i
    return bi


def picture(odb_path, step_name, which, scale, view, name, strakes, peak_steps):
    found = find_odb(odb_path)
    if found is None:
        log('missing %s' % odb_path)
        return
    odb = open_odb(found)
    try:
        vp = session.viewports[session.currentViewportName]
        vp.setValues(displayedObject=odb)
        job = os.path.splitext(os.path.basename(odb_path))[0]
        fi = frame_index(odb, step_name, which, peak_steps.get(job, -1))
        si = list(odb.steps.keys()).index(step_name)
        vp.odbDisplay.setFrame(step=si, frame=fi)
        # only the tower shell (no flange beam, no reference points)
        # only the tower shell (no flange beam, no reference points); for close-ups only some strakes
        try:
            if strakes:
                inst = odb.rootAssembly.instances['TOWER-1']
                names = tuple(['TOWER-1.' + k for k in strakes if k in inst.elementSets.keys()])
                leaf = dgo.LeafFromElementSets(elementSets=names)
            else:
                leaf = dgo.LeafFromPartInstance(partInstanceName=('TOWER-1',))
            vp.odbDisplay.displayGroup.replace(leaf=leaf)
        except Exception as exc:
            log('  (display group not set: %s)' % exc)
        vp.odbDisplay.display.setValues(plotState=(CONTOURS_ON_DEF,))
        vp.odbDisplay.setPrimaryVariable(variableLabel='U', outputPosition=NODAL,
                                         refinement=(INVARIANT, 'Magnitude'))
        vp.odbDisplay.commonOptions.setValues(deformationScaling=UNIFORM, uniformScaleFactor=scale,
                                              visibleEdges=FEATURE)
        try:
            vp.odbDisplay.contourOptions.setValues(showMaxLocation=OFF, showMinLocation=OFF,
                                                   contourStyle=CONTINUOUS)
        except Exception:
            pass
        vp.viewportAnnotationOptions.setValues(triad=OFF, title=OFF, state=OFF, compass=OFF,
                                               legend=OFF)
        session.printOptions.setValues(vpDecorations=OFF, vpBackground=OFF, reduceColors=False)
        # the viewport must have the same shape as the picture, otherwise the tower is drawn small
        if strakes:
            vp.restore()
            vp.setValues(width=200.0, height=200.0)
            session.pngOptions.setValues(imageSize=(1800, 1800))
        else:
            vp.restore()
            vp.setValues(width=100.0, height=200.0)
            session.pngOptions.setValues(imageSize=(1200, 2400))
        if view == 'side':
            vp.view.setViewpoint(viewVector=(1.0, 0.15, 0.0), cameraUpVector=(0.0, 1.0, 0.0))
        else:
            vp.view.setValues(session.views['Iso'])
        vp.view.fitView()
        session.printToFile(fileName=os.path.join(OUT, name), format=PNG, canvasObjects=(vp,))
        log('picture %s: %s frame %d (%s), scale %.0f, %s view, %s' % (name, odb_path, fi, which, scale, view,
                                                                         'strakes ' + ' '.join(strakes) if strakes else 'whole tower'))
    except Exception as exc:
        log('  picture %s failed: %s' % (name, exc))
    finally:
        odb.close()


def main():
    if not os.path.exists(OUT):
        os.makedirs(OUT)
    if os.path.exists(os.path.join(OUT, 'post_figures_log.txt')):
        os.remove(os.path.join(OUT, 'post_figures_log.txt'))
    log('8-MW tower - post figures')
    peak_steps = {}
    for job in NL_JOBS:
        try:
            k = curve(job)
            if k is not None:
                peak_steps[job] = k
        except Exception as exc:
            log('curve %s failed: %s' % (job, exc))
    for p in PICS:
        picture(p[0], p[1], p[2], p[3], p[4], p[5], p[6], peak_steps)
    log('Done. Files in %s' % os.path.abspath(OUT))


main()
