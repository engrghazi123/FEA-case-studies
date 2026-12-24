# -*- coding: utf-8 -*-
"""Charts from the result tables (python make_figures.py). The stress picture (3_) also needs the ANSYS .rst files, pyvista and
ansys-mapdl-reader: python make_figures.py FOLDER_WITH_RST"""
import sys, math
import matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt
import bolt_fatigue_bending as B
INK, INK2, GRID, OR, BL = '#191919', '#666666', '#e6e6e6', '#d9620a', '#257de0'
plt.rcParams.update({'font.family': 'DejaVu Sans', 'font.size': 13, 'axes.edgecolor': '#b0b0b0', 'xtick.color': INK2,
                     'ytick.color': INK2, 'axes.spines.top': False, 'axes.spines.right': False})


def sn(z, FV=1680., a=150., b=120., p=.17, q=.83):          # Schmidt-Neuper, as in Case 05
    lam = (.7 * a + b) / (.7 * a); z1 = (a - .5 * b) / (a + b) * FV; z2 = FV / (lam * q)
    return FV + p * z if z <= z1 else lam * z if z > z2 else FV + p * z1 + (lam * z2 - FV - p * z1) * (z - z1) / (z2 - z1)


def frame(t1, t2, sub):
    fig, ax = plt.subplots(figsize=(10.8, 10.8), dpi=100); fig.subplots_adjust(left=.12, right=.95, top=.76, bottom=.13)
    fig.text(.04, .945, t1, fontsize=24, fontweight='bold', color=INK); fig.text(.04, .9, t2, fontsize=24, fontweight='bold', color=OR)
    fig.text(.04, .815, sub, fontsize=13.5, color=INK2); ax.grid(color=GRID); ax.set_axisbelow(True)
    return fig, ax


fig, ax = frame('A solid bolt in ANSYS gives nearly the', 'same bolt force as the beam bolt in Abaqus.',
                'Bolted L-flange of a wind turbine tower, one M64 bolt, preload 1680 kN.\nWall pulled up to 1500 kN per bolt. Flat flange and a 2 mm gap at the wall side.')
zz = [10. * i for i in range(151)]
ax.plot(zz, [sn(z) for z in zz], color='#9c9c9c', lw=2.5, ls=':', label='Schmidt-Neuper hand method')
for (run, ab, name), c in zip(B.RUNS, (BL, OR)):
    R = B.ansys(run); F, _ = B.abaqus(ab)
    ax.plot([r[0] for r in R], [r[1] for r in R], color=c, lw=3, label='ANSYS solid bolt, ' + ('flat flange' if name == 'no gap' else name))
    zs = [100. * i for i in range(1, 16)]
    ax.plot(zs, [B.at(F, z) for z in zs], 'o', mfc='white', mec=c, mew=2, ms=8, label='Abaqus beam bolt, ' + ('flat flange' if name == 'no gap' else name))
ax.set_xlim(0, 1520); ax.set_ylim(1600, 3300); ax.set_xlabel('Wall force per bolt, Z (kN)', fontsize=14); ax.set_ylabel('Bolt force (kN)', fontsize=14)
ax.legend(loc='upper left', frameon=False)
fig.savefig('figures/1_bolt_force.png'); plt.close(fig)

T = B.table()
fig, ax = frame('Count the bolt bending too: the calculated', 'fatigue life becomes 3 to 5 times shorter.',
                'Life of the M64 bolt for wall force cycles 0 to Z to 0, forces and bending from ANSYS.\nEN 1993-1-9 detail 50 with the size factor for M64. "3 to 5 times" is for Z = 800 to 1200 kN.')
for name, c in (('no gap', BL), ('2 mm gap', OR)):
    for k, ls, lab in (('N_axial', '--', 'pull only'), ('N_with_bending', '-', 'pull and bending')):
        P = [(t['Z_kN'], t[k]) for t in T if t['case'] == name and t[k] < 1e12 and t['Z_kN'] <= 1200]
        ax.plot(*zip(*P), color=c, lw=3, ls=ls, marker='o', ms=5, label=('Flat flange, ' if name == 'no gap' else '2 mm gap, ') + lab)
ax.set_yscale('log'); ax.set_xlim(450, 1220); ax.set_ylim(1e3, 3e8); ax.set_xlabel('Largest wall force per bolt, Z (kN)', fontsize=14)
ax.set_ylabel('Bolt life (cycles)', fontsize=14); ax.legend(loc='upper right', frameon=False, handlelength=4)
fig.text(.04, .03, 'This compares cases. It is not a life prediction: constant cycles, elastic steel, no real thread.', fontsize=12, color=INK2)
fig.savefig('figures/2_bolt_life_bending.png'); plt.close(fig)

if len(sys.argv) > 1:
    import numpy as np, pyvista as pv
    from ansys.mapdl import reader as R
    pv.OFF_SCREEN = True; imgs = []
    for run in ('FL_A_tension', 'FL_D_tension_gap2'):
        r = R.read_binary(sys.argv[1] + '/' + run + '.rst'); g = r.grid.copy()
        num = g['ansys_node_num']; ix = {n: i for i, n in enumerate(num)}
        def field(s, what):
            n, v = what(s); out = np.full((len(num), v.shape[1]), np.nan)
            for a, b in zip(n, v):
                if a in ix: out[ix[a]] = b
            return out
        last = r.nsets - 1
        u0, u = (field(s, r.nodal_solution)[:, :3] for s in (2, last)); s = field(last, r.nodal_stress)
        vm = np.sqrt(.5 * ((s[:, 0] - s[:, 1]) ** 2 + (s[:, 1] - s[:, 2]) ** 2 + (s[:, 2] - s[:, 0]) ** 2) + 3 * (s[:, 3:] ** 2).sum(1))
        du = u - u0; du = du - np.nanmean(du[(abs(g.points[:, 2]) < 2) & (g.points[:, 0] < 2692)], 0)
        g.points = np.asarray(g.points) + np.nan_to_num(u0) + 30 * np.nan_to_num(du); g['vm'] = vm
        t = g['ansys_elem_type_num'] if 'ansys_elem_type_num' in g.cell_data else None
        g = pv.UnstructuredGrid(g).extract_cells(np.nonzero(g.celltypes == 12)[0]); c = g.cell_centers().points
        g = g.extract_cells(np.nonzero(abs(c[:, 2]) < 480)[0])
        p = pv.Plotter(window_size=(900, 1300)); p.set_background('white')
        assert 'vm' in g.point_data
        p.add_mesh(g.extract_surface(algorithm='dataset_surface'), scalars='vm', cmap='turbo', clim=(0, 1000), n_colors=10, show_scalar_bar=False, lighting=False)
        p.camera_position = [(2860, -3000, 0), (2860, 0, 0), (0, 0, 1)]; p.enable_parallel_projection(); p.camera.parallel_scale = 440
        imgs.append(p.screenshot(return_img=True)); p.close()
    fig, axs = plt.subplots(1, 2, figsize=(10.8, 10.8), dpi=100); fig.subplots_adjust(left=.02, right=.98, top=.8, bottom=.13, wspace=.02)
    for a, i, t in zip(axs, imgs, ('Flat flange', '2 mm gap at the wall side, closed by the bolt')):
        a.imshow(i); a.axis('off'); a.set_title(t, fontsize=14, color=INK)
    fig.text(.04, .945, 'When the wall pulls, the flange opens', fontsize=24, fontweight='bold', color=INK)
    fig.text(.04, .9, 'and the bolt is pulled and bent.', fontsize=24, fontweight='bold', color=OR)
    fig.text(.04, .855, 'ANSYS, wall force 1500 kN per bolt. Movement after tightening shown 30 times larger.', fontsize=13.5, color=INK2)
    cax = fig.add_axes([.2, .085, .6, .02]); cb = fig.colorbar(matplotlib.cm.ScalarMappable(matplotlib.colors.Normalize(0, 1000), plt.get_cmap('turbo', 10)), cax=cax, orientation='horizontal', ticks=range(0, 1001, 200))
    cb.set_label('Von Mises stress (MPa), elastic steel', fontsize=12.5); fig.savefig('figures/3_flange_stress.png')
