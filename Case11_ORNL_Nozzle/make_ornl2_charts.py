# -*- coding: utf-8 -*-
"""Case 11 charts: ORNL Model 2 (internal pressure 60 psi) - measured strain-gauge stresses (ORNL-5021, Table A.1)
against the Abaqus shell model (fine mesh). All stresses divided by the nominal stress p R_m / t = 2970 psi.
Run: python make_ornl2_charts.py [Case11 folder]
Needs results_ornl2_shell_fine1p5/ornl2_compare.csv (+ fe_lines.csv for smooth model lines) and
results_ornl2_shell/ornl2_compare.csv (normal mesh, for the mesh check).
Writes figures/chart_ornl2_crotch.png, figures/chart_ornl2_lines.png, figures/chart_ornl2_parity.png and
results_ornl2_shell_fine1p5/ornl2_summary.csv."""
import csv, math, os, sys
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D

BASE = sys.argv[1] if len(sys.argv) > 1 else '.'
FIG = os.path.join(BASE, 'figures'); os.makedirs(FIG, exist_ok=True)
RES = os.path.join(BASE, 'results_ornl2_shell_fine1p5')
RES1 = os.path.join(BASE, 'results_ornl2_shell')
SNOM = 2970.0
INK, INK2, GRID = '#191919', '#666666', '#e6e6e6'
BLUE, GREY, ORANGE = '#257de0', '#9c9c9c', '#e8710a'
plt.rcParams.update({'font.family': 'DejaVu Sans', 'font.size': 13, 'axes.edgecolor': '#b0b0b0',
                     'xtick.color': INK2, 'ytick.color': INK2, 'axes.spines.top': False, 'axes.spines.right': False})


def load(path):
    return list(csv.DictReader(open(path)))


rows = load(os.path.join(RES, 'ornl2_compare.csv'))
rows1 = load(os.path.join(RES1, 'ornl2_compare.csv'))
fl_path = os.path.join(RES, 'fe_lines.csv')
fel = load(fl_path) if os.path.exists(fl_path) else []
for r in rows:
    r['at_junction'] = (r['pos'] == '*')          # 2 rosettes exactly on the junction line: not valid for a shell model
N = lambda r, k: float(r[k]) / SNOM


# ---------------------------------------------------------------- summary (every number in the README comes from here)
def groups(rr):
    g = {}
    for r in rr:
        if r['pos'] == '*' or r['FE_P1'] == '':
            continue
        key = ('crotch' if r['line'].startswith('crotch') else r['line']) + '-' + r['member']
        g.setdefault(key, []).append(r)
    return g


def stats(sel):
    err = [abs(float(r['FE_P1']) - float(r['meas_P1'])) / SNOM for r in sel] + \
          [abs(float(r['FE_P2']) - float(r['meas_P2'])) / SNOM for r in sel]
    return len(sel), sum(err) / len(err), max(err)


g2, g1 = groups(rows), groups(rows1)
out = open(os.path.join(RES, 'ornl2_summary.csv'), 'w')
out.write('group,rosettes,mean_abs_error_x_nominal,largest_error_x_nominal,mean_abs_error_normal_mesh\n')
for key in ('0-C', '0-N', '180-C', '270-C', '270-N', 'crotch-C', 'crotch-N'):
    if key in g2:
        n, m, mx = stats(g2[key]); m1 = stats(g1[key])[1]
        out.write('%s,%d,%.3f,%.3f,%.3f\n' % (key, n, m, mx, m1))
allg = [r for k in g2 for r in g2[k]]
n, m, mx = stats(allg)
out.write('all (without the 2 junction-line rosettes),%d,%.3f,%.3f,%.3f\n' % (n, m, mx, stats([r for k in g1 for r in g1[k]])[1]))
pk = max((r for r in rows if r['FE_P1'] != ''), key=lambda r: float(r['meas_P1']))
out.write('peak: measured %.2f at %s-%s-%s-%s; model %.2f there (%.0f %% lower)\n'
          % (N(pk, 'meas_P1'), pk['surface'], pk['line'], pk['member'], pk['pos'], N(pk, 'FE_P1'),
             100 * (1 - float(pk['FE_P1']) / float(pk['meas_P1']))))
out.close()


def sel(line, member, surf):
    return [r for r in rows if r['line'] == line and r['member'] == member and r['surface'] == surf]


def fe_line(line, member, surf):
    pts = [(float(r['s_in_or_phi_deg']), float(r['FE_TRANS']) / SNOM, float(r['FE_LONG']) / SNOM) for r in fel
           if r['line'] == line and r['member'] == member and r['surface'] == surf]
    return sorted(pts)


def draw(ax, line, member, surf, xs_key):
    if line == 'crotch':
        rr = [r for r in rows if r['line'].startswith('crotch') and r['member'] == member and r['surface'] == surf]
        rr += [r for r in rows if r['line'] in ('0', '180', '270') and r['member'] == member and r['surface'] == surf
               and r['pos'] == 'A' and not any(q['line'] == 'crotch' + r['line'] for q in rr)]
        xs = lambda r: float(r['line'].replace('crotch', '')) if r['line'].startswith('crotch') else float(r['line'])
        rr += [dict(r, line='crotch360') for r in rr if xs(r) == 0.0]      # 0 deg shown again at 360 deg
    else:
        rr = sel(line, member, surf)
        xs = lambda r: float(r['s_in'])
    fl = fe_line(line, member, surf)
    if fl:
        ax.plot([p[0] for p in fl], [p[1] for p in fl], '-', lw=2.2, color=BLUE, zorder=2)
        ax.plot([p[0] for p in fl], [p[2] for p in fl], '-', lw=2.2, color=ORANGE, zorder=2)
    else:                                   # no dense file yet: model values at the gauges
        rs = sorted(rr, key=xs)
        ax.plot([xs(r) for r in rs if r['FE_TRANS']], [N(r, 'FE_TRANS') for r in rs if r['FE_TRANS']], '-', lw=2,
                color=BLUE, zorder=2)
        ax.plot([xs(r) for r in rs if r['FE_LONG']], [N(r, 'FE_LONG') for r in rs if r['FE_LONG']], '-', lw=2,
                color=ORANGE, zorder=2)
    for r in rr:
        mk = dict(ms=7.5, mew=1.6, zorder=4)
        hollow = r['at_junction']
        ax.plot(xs(r), N(r, 'meas_TRANS'), 'o', color=BLUE, mfc='white' if hollow else BLUE, mec=BLUE, **mk)
        ax.plot(xs(r), N(r, 'meas_LONG'), 'D', color=ORANGE, mfc='white' if hollow else ORANGE, mec=ORANGE,
                **dict(mk, ms=6.5))
    ax.axhline(0, color='#c8c8c8', lw=1, zorder=1)
    ax.grid(axis='y', color=GRID); ax.set_axisbelow(True)


LEG = ([Line2D([], [], color=BLUE, marker='o', ls='', ms=8), Line2D([], [], color=BLUE, lw=2.2),
        Line2D([], [], color=ORANGE, marker='D', ls='', ms=7), Line2D([], [], color=ORANGE, lw=2.2)],
       ['test, across the gauge line', 'model, across', 'test, along the gauge line', 'model, along'])

# ---------------------------------------------------------------- chart 1: round the junction (outer surface)
fig = plt.figure(figsize=(10.8, 13.5), dpi=100)
axs = [fig.add_axes([0.10, 0.44, 0.85, 0.27]), fig.add_axes([0.10, 0.10, 0.85, 0.27])]
for ax, member, name in zip(axs, ('C', 'N'), ('cylinder', 'nozzle')):
    draw(ax, 'crotch', member, 'O', None)
    ax.set_xlim(-8, 368); ax.set_ylim(-1, 10.5)
    ax.set_xticks([0, 45, 90, 135, 180, 225, 270, 315, 360])
    ax.set_ylabel('stress / nominal', fontsize=13)
    ax.set_title('Outside of the %s, 1/8 in. from the junction' % name, loc='left', fontsize=14.5,
                 fontweight='bold', color=INK)
axs[1].set_xlabel('angle round the nozzle (deg);  0 = towards the free end,  90 / 270 = sides (saddle)', fontsize=12.5)
pkr = [r for r in rows if r['line'] == 'crotch180' and r['member'] == 'N' and r['surface'] == 'O'][0]
axs[1].annotate('test %.1f' % N(pkr, 'meas_TRANS'), xy=(180, N(pkr, 'meas_TRANS')), xytext=(214, 9.4),
                fontsize=12.5, fontweight='bold', color=BLUE, va='center',
                arrowprops=dict(arrowstyle='-', color=BLUE, lw=1))
axs[1].annotate('model %.1f' % N(pkr, 'FE_TRANS'), xy=(180, N(pkr, 'FE_TRANS')), xytext=(214, 7.6),
                fontsize=12.5, fontweight='bold', color=BLUE, va='center',
                arrowprops=dict(arrowstyle='-', color=BLUE, lw=1))
fig.text(0.04, 0.955, 'My model agrees with the 1975 analysis,', fontsize=23, fontweight='bold', color=INK)
fig.text(0.04, 0.918, 'and both stay below the measured peak.', fontsize=23, fontweight='bold', color=BLUE)
fig.text(0.04, 0.835, 'Nozzle on a cylinder (d/D = 1, D/t = 100), internal pressure 60 psi. Dots: strain gauges\n'
         '(ORNL-5021, 1975). Lines: Abaqus shell model. Peak at 180 deg: test %.1f, my model %.1f,\n'
         'ORNL\'s 1975 shell model about 6.2 (read from their Fig. 12).'
         % (N(pkr, 'meas_TRANS'), N(pkr, 'FE_TRANS')), fontsize=14, color=INK2)
fig.legend(LEG[0], LEG[1], loc='upper left', bbox_to_anchor=(0.035, 0.80), ncol=2, frameon=False, fontsize=12.5,
           columnspacing=1.5)
fig.text(0.04, 0.025, 'Stress / nominal = stress / (p R_m / t) = stress / 2970 psi.  "Across" = perpendicular to the gauge line '
         '(here: round the junction).\nModel: S4R shells on the mid-surfaces, fine mesh (701 000 elements); the normal mesh '
         'gives the same values within about 1 %.', fontsize=11, color=INK2)
fig.savefig(os.path.join(FIG, 'chart_ornl2_crotch.png'))
plt.close(fig)

# ---------------------------------------------------------------- chart 2: the 0 and 270 deg gauge lines
fig, axs = plt.subplots(4, 2, figsize=(10.8, 13.5), dpi=100)
fig.subplots_adjust(left=0.09, right=0.98, top=0.80, bottom=0.06, hspace=0.45, wspace=0.18)
for i, (line, surf) in enumerate((('0', 'O'), ('0', 'I'), ('270', 'O'), ('270', 'I'))):
    for j, member in enumerate(('C', 'N')):
        ax = axs[i][j]
        draw(ax, line, member, surf, None)
        ax.set_xlim(0, 8.3 if not (line == '270' and member == 'N') else 11.5)
        ax.set_title('%s deg line, %s of %s' % (line, 'outside' if surf == 'O' else 'inside',
                                                 'cylinder' if member == 'C' else 'nozzle'),
                     loc='left', fontsize=12.5, fontweight='bold', color=INK)
        if j == 0:
            ax.set_ylabel('stress / nominal', fontsize=12)
        if i == 3:
            ax.set_xlabel('distance from the junction (in.)', fontsize=12)
fig.text(0.04, 0.955, 'Along the gauge lines: close away from the junction,', fontsize=21, fontweight='bold', color=INK)
fig.text(0.04, 0.92, 'low near it.', fontsize=21, fontweight='bold', color=BLUE)
fig.text(0.04, 0.878, '0 deg line = longitudinal plane of symmetry; 270 deg line = transverse plane. Same data and model '
         'as the first chart.', fontsize=12.5, color=INK2)
fig.legend(LEG[0], LEG[1], loc='upper left', bbox_to_anchor=(0.035, 0.866), ncol=4, frameon=False, fontsize=11,
           columnspacing=1.0, handletextpad=0.4)
fig.savefig(os.path.join(FIG, 'chart_ornl2_lines.png'))
plt.close(fig)

# ---------------------------------------------------------------- chart 3: all rosettes, model vs test
fig = plt.figure(figsize=(10.8, 13.5), dpi=100)
ax = fig.add_axes([0.11, 0.12, 0.84, 0.64])
lim = (-4, 10)
ax.fill_between(lim, [lim[0] - 1, lim[1] - 1], [lim[0] + 1, lim[1] + 1], color='#f0f0f0', lw=0, zorder=0)
ax.plot(lim, lim, color=INK2, lw=1, zorder=1)
for kind, col, mk, lab in (('lines', BLUE, 'o', 'gauge lines (0, 180, 270 deg)'),
                           ('crotch', ORANGE, 'D', 'round the junction (1/8 in.)')):
    rr = [r for r in rows if r['FE_P1'] != '' and r['pos'] != '*' and
          (r['line'].startswith('crotch') == (kind == 'crotch'))]
    for key in ('P1', 'P2'):
        ax.plot([N(r, 'meas_' + key) for r in rr], [N(r, 'FE_' + key) for r in rr], mk, ms=7, color=col, mec='white',
                mew=0.8, alpha=0.9, zorder=3, label=lab if key == 'P1' else None)
ax.annotate('the highest gauge:\ntest %.1f, model %.1f' % (N(pk, 'meas_P1'), N(pk, 'FE_P1')),
            xy=(N(pk, 'meas_P1'), N(pk, 'FE_P1')), xytext=(6.2, 3.2), fontsize=12.5, color=INK,
            arrowprops=dict(arrowstyle='-', color=INK2, lw=1))
ax.set_xlim(*lim); ax.set_ylim(*lim); ax.set_aspect('equal')
ax.set_xlabel('test: principal stress / nominal', fontsize=13)
ax.set_ylabel('model: principal stress / nominal', fontsize=13)
ax.grid(color=GRID); ax.set_axisbelow(True)
ax.legend(loc='upper left', frameon=False, fontsize=12.5)
nall, mall, _ = stats(allg)
fig.text(0.04, 0.955, 'All %d rosettes, both principal stresses.' % nall, fontsize=23, fontweight='bold', color=INK)
fig.text(0.04, 0.918, 'Mean difference: %.2f x nominal.' % mall, fontsize=23, fontweight='bold', color=BLUE)
fig.text(0.04, 0.84, 'On the line = perfect agreement. Grey band = within 1 x nominal (2970 psi).\nPoints below the line: '
         'the model is lower than the test.', fontsize=14, color=INK2)
fig.text(0.04, 0.03, 'Without the 2 rosettes exactly on the junction line (a shell model has no valid value there).',
         fontsize=11, color=INK2)
fig.savefig(os.path.join(FIG, 'chart_ornl2_parity.png'))
plt.close(fig)
print(open(os.path.join(RES, 'ornl2_summary.csv')).read())
