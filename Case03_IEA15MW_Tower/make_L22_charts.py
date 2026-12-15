# -*- coding: utf-8 -*-
"""L22 charts (matplotlib): python make_L22_charts.py <fatigue folder> <figure folder>"""
import csv, os, sys
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

F = sys.argv[1]
OUT = sys.argv[2]
INK, GREY, RED, BLUE, LBLUE, LRED = '#1a1a1a', '#666666', '#e8474a', '#247de0', '#82b4f0', '#f08f91'
plt.rcParams.update({'font.family': 'DejaVu Sans', 'font.size': 12})


def rows(name):
    with open(os.path.join(F, name)) as f:
        return list(csv.DictReader(f))


def header(fig, l1, l2, sub):
    fig.text(0.05, 0.955, l1, fontsize=21, weight='bold', color=INK, va='top')
    fig.text(0.05, 0.905, l2, fontsize=21, weight='bold', color=BLUE, va='top')
    fig.text(0.05, 0.85, sub, fontsize=12, color=GREY, va='top', linespacing=1.5)


# ---------- chart 1: allowable moment range per detail ----------
fat = rows('fatigue_L22.csv')
def get(detail_start, job):
    r = [r for r in fat if r['detail'].startswith(detail_start) and r['job'] == job][0]
    return float(r['dM_allow_base_1e7_MNm']), float(r['stress_at_415MNm_MPa']), r['SN_curve']

bars = [
    ('Door, no frame\ncut edge, manual cut (C)', get('Bare door, cut edge, manual', 'DOOR_FAT_fine4'), RED),
    ('Door with a frame\nweld hot spot (D)', get('Door frame weld', 'DOORFR_FAT_fine4'), BLUE),
    ('Door, no frame\ncut edge, machine cut (B2)', get('Bare door, cut edge, machine', 'DOOR_FAT_fine4'), LRED),
    ('Girth weld, 106 m\n+2 mm misalignment (D)', get('Girth weld S07/S08', 'NODOOR_FAT'), '#9b9b9b'),
    ('Worst girth weld, 28 m\n(D)', get('Girth weld S01/S02', 'NODOOR_FAT'), '#9b9b9b'),
]
ref = bars[-1][1][0]
fig = plt.figure(figsize=(10.8, 13.5), dpi=100)
header(fig, 'Fatigue at the tower base: the door decides,', 'not the girth welds',
       'IEA 15 MW tower, assumed door 1.3 m x 2.6 m at 3.5 m above the tower base. DNV-RP-C203.\n'
       'Largest damage-equivalent base-moment RANGE at 10$^7$ cycles that each detail can take.')
ax = fig.add_axes([0.36, 0.30, 0.58, 0.47])
ys = list(range(len(bars)))[::-1]
for y, (lab, (dm, s, c), col) in zip(ys, bars):
    ax.barh(y, dm, color=col, height=0.6)
    ax.text(dm - 3, y, '%.0f MNm' % dm, ha='right', va='center', color='white', weight='bold', fontsize=14)
    ax.text(dm + 3, y, '%.2f x' % (dm / ref), ha='left', va='center', color=GREY, fontsize=12)
ax.set_yticks(ys)
ax.set_yticklabels([b[0] for b in bars], color=GREY, fontsize=12.5)
ax.set_xlim(0, 175)
ax.set_xlabel('Allowed damage-equivalent base-moment range at 10$^7$ cycles (MNm)', color=INK, fontsize=12.5)
for sp in ('top', 'right'):
    ax.spines[sp].set_visible(False)
ax.spines['left'].set_color('#999999')
ax.spines['bottom'].set_color('#999999')
ax.tick_params(colors=GREY)
ax.xaxis.grid(True, color='#e6e6e6')
ax.set_axisbelow(True)
fig.text(0.05, 0.215,
         'Numbers after the bars: allowed range / allowed range of the worst girth weld. At the same load the life\n'
         'changes with (ratio)$^m$, m = 3 to 5: the door with a frame lasts about %.0f to %.0f times shorter than the\n'
         'worst girth weld. The frame lowers the peak stress by 32 %%, but its weld (curve D) is a weaker detail than\n'
         'a cut edge (curve C), so the door with a frame and the bare door end up close.'
         % ((ref / bars[1][1][0]) ** 3, (ref / bars[1][1][0]) ** 5),
         fontsize=11.5, color=GREY, va='top', linespacing=1.55)
fig.text(0.05, 0.10,
         'Wind on the door side (the worst direction). Wind turned 90 deg: the door is 3.4 x (bare) and 5.0 x (frame)\n'
         'less critical. Linear shell model, bending only; edge elements 10 mm (20 mm within 3 %). Door, frame, weld\n'
         'width (L = t) and misalignment are ASSUMED. Fatigue design factor not included (DFF = 1).',
         fontsize=10.5, color=GREY, va='top', linespacing=1.55)
fig.savefig(os.path.join(OUT, 'chart_L22_fatigue_details.png'))
plt.close(fig)

# ---------- chart 2: stress along the door edge ----------
def edge(job):
    d = {}
    for r in rows('door_edge_%s.csv' % job):
        key = (round(float(r['z_mm']), 1), round(float(r['y_mm']), 1))
        e, h, p = abs(float(r['edge_stress_MPa'])), float(r['hs_eff_MPa']), float(r['pos_deg'])
        old = d.get(key)
        if old is None:
            d[key] = [p, e, h]
        else:
            old[1], old[2] = max(old[1], e), max(old[2], h)
    v = sorted(d.values())
    return [a[0] for a in v], [a[1] for a in v], [a[2] for a in v]

fig = plt.figure(figsize=(12.0, 8.6), dpi=100)
header(fig, 'Stress around the door edge: the frame moves the peak', 'from the corners of the straight sides to the round ends',
       'Wind on the door side, base moment 415 MNm, larger of the two shell surfaces (absolute value), edge elements 10 mm.')
ax = fig.add_axes([0.08, 0.26, 0.88, 0.50])
p, e, h = edge('DOOR_FAT_fine4')
ax.plot(p, e, color=RED, lw=2.2, label='Door, no frame: stress at the cut edge')
p, e, h = edge('DOORFR_FAT_fine4')
ax.plot(p, e, color=BLUE, lw=2.2, label='Door with a frame: stress at the edge (weld line)')
ax.plot(p, h, color=LBLUE, lw=2.0, ls='--', label='Door with a frame: effective hot-spot stress (method A)')
ax.axhline(130.7, color=GREY, lw=1.2, ls=':')
ax.text(100, 137, 'no door: 130.7 MPa', ha='center', color=GREY, fontsize=11)
ax.set_xlim(0, 360)
ax.set_ylim(0, 440)
ax.set_xticks([0, 45, 90, 135, 180, 225, 270, 315, 360])
ax.set_xticklabels(['side\n(+z)', '', 'top', '', 'side\n(-z)', '', 'bottom', '', 'side\n(+z)'], color=GREY)
ax.set_ylabel('Stress (MPa)', color=INK)
ax.set_xlabel('Position along the door edge', color=INK)
for sp in ('top', 'right'):
    ax.spines[sp].set_visible(False)
ax.tick_params(colors=GREY)
ax.grid(True, color='#ececec')
ax.legend(loc='upper left', bbox_to_anchor=(0.0, -0.17), ncol=1, frameon=False, fontsize=11)
fig.savefig(os.path.join(OUT, 'chart_L22_door_edge.png'))
plt.close(fig)
print('charts written')
