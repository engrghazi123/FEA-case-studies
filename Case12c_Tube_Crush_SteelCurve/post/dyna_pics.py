"""Shared helpers for the LS-DYNA pictures (read one state of a d3plot, build the surface, mirror quarter models, render).
Needs numpy, matplotlib, lasso-python, pyvista (off-screen rendering). Colour = effective plastic strain, largest value
through the thickness; grey = no plastic strain."""
import os
import re

import matplotlib
import numpy as np
import pyvista as pv
from lasso.dyna import D3plot, ArrayType as A
from matplotlib.colors import ListedColormap

pv.OFF_SCREEN = True
_base = matplotlib.colormaps['YlOrRd'](np.linspace(0.15, 1, 240))
CMAP = ListedColormap(np.vstack([np.tile([0.78, 0.80, 0.83, 1.0], (16, 1)), _base]))   # grey band = elastic
BAR = dict(title='Plastic strain (-)', vertical=False, position_x=0.30, position_y=0.04, width=0.4, height=0.06,
           color='black', fmt='%.2f', title_font_size=26, label_font_size=22)


def d3plot_interval(kfile):
    """Output interval of the d3plot (first number after *DATABASE_BINARY_D3PLOT) from the keyword file."""
    lines = open(kfile).read().splitlines()
    for i, l in enumerate(lines):
        if l.strip().upper().startswith('*DATABASE_BINARY_D3PLOT'):
            return float(lines[i + 1].split(',')[0])
    raise ValueError('no *DATABASE_BINARY_D3PLOT in ' + kfile)


def end_time(kfile):
    lines = open(kfile).read().splitlines()
    for i, l in enumerate(lines):
        if l.strip().upper().startswith('*CONTROL_TERMINATION'):
            return float(lines[i + 1].split(',')[0])
    raise ValueError('no *CONTROL_TERMINATION in ' + kfile)


def load_state(run_dir, job, time=None, last=False):
    """Read only the state nearest to 'time' (or the last state). State i is at i x interval."""
    k = os.path.join(run_dir, job + '.k')
    dt = d3plot_interval(k)
    n_max = int(round(end_time(k) / dt))
    i = n_max if last or time is None else int(round(time / dt))
    for j in range(min(i, n_max), -1, -1):         # the run may have ended a few states early
        try:
            d = D3plot(os.path.join(run_dir, 'd3plot'), state_filter={j}, buffered_reading=True,
                       state_array_filter=[A.node_displacement, A.global_timesteps,
                                           A.element_shell_effective_plastic_strain])
            if len(d.arrays[A.global_timesteps]):
                return d
        except Exception:
            pass
    raise RuntimeError('no state read for ' + job)


def titles(d):
    out = []
    for x in d.arrays[A.part_titles]:
        s = x.decode('latin-1') if isinstance(x, (bytes, bytearray)) else str(x)
        out.append(s.strip().strip("b'").lower())
    return out


def shells(d):
    """Current node positions, shell connectivity, plastic strain per shell, part index per shell, part titles."""
    X = d.arrays[A.node_displacement][-1]
    idx = d.arrays[A.element_shell_node_indexes]
    pe = d.arrays[A.element_shell_effective_plastic_strain][-1].max(axis=1)
    return X, idx, pe, d.arrays[A.element_shell_part_indexes], titles(d)


def part_mask(part_idx, tl, *words):
    keep = [i for i, t in enumerate(tl) if any(w in t for w in words)]
    return np.isin(part_idx, keep)


def poly(P, quads, cell=None):
    m = pv.PolyData(np.asarray(P, float), np.hstack([np.full((len(quads), 1), 4), quads]).ravel())
    if cell is not None:
        m.cell_data['pe'] = cell
    return m


def render(path, deform, solid, cam, vmax, size, solid_color='#3f6fd1', opacity=0.3, bar=None, labels=None,
           parallel=False, scale=None):
    bar = dict(BAR, n_labels=6, **(bar or {}))
    if vmax > 0.2:
        bar['fmt'] = '%.1f'
    p = pv.Plotter(off_screen=True, window_size=size)
    p.set_background('white')
    for i, m in enumerate(deform if isinstance(deform, list) else [deform]):
        p.add_mesh(m, scalars='pe', cmap=CMAP, clim=(0, vmax), smooth_shading=True, specular=0.25,
                   show_scalar_bar=(i == 0), scalar_bar_args=bar)
    for m in (solid if isinstance(solid, list) else ([solid] if solid is not None else [])):
        p.add_mesh(m, color=solid_color, opacity=opacity, smooth_shading=True)
    if labels:
        pts, txt = labels
        p.add_point_labels(pts, txt, font_size=26, text_color='black', shape=None, show_points=False,
                           always_visible=True, justification_horizontal='center')
    p.camera_position = cam
    if parallel:
        p.enable_parallel_projection()
        if scale:
            p.camera.parallel_scale = scale
    p.screenshot(path)
    p.close()
    print('written', path)


def mirror4(X, idx, sel, cell, zmid, to_display):
    """Quarter model (symmetry planes y = 0 and z = zmid) mirrored to the whole part. to_display(P) -> display coords."""
    blocks = []
    for sy in (1, -1):
        for sz in (1, -1):
            P = X.copy()
            P[:, 1] *= sy
            P[:, 2] = zmid + sz * (P[:, 2] - zmid)
            q = idx[sel] if sy * sz > 0 else idx[sel][:, ::-1]      # one mirror turns the faces round
            blocks.append(poly(to_display(P), q, None if cell is None else cell[sel]))
    return blocks[0].merge(blocks[1:])
