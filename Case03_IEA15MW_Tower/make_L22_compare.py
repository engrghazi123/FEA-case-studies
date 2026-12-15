"""L22 side-by-side pictures: largest principal stress magnitude around the tower door, same colour scale.
Usage: python make_L22_compare.py <results_L22 folder> <figure folder>
Reads fat_door_<job>.csv (node-averaged S11 hoop, S22 axial, S12; section points 1 and 5)."""
import sys, os, csv, math
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import matplotlib.tri as mtri

RES, OUT = sys.argv[1], sys.argv[2]
DOOR_W, DOOR_H, DOOR_YC = 1300.0, 2600.0, 3500.0
W2, HS = DOOR_W / 2.0, DOOR_H / 2.0 - DOOR_W / 2.0
SG = -1.0          # S12 sign in the (z, y) frame, found by the free-edge traction check in post_L22_fatigue.py
NOM = 130.7        # MPa, nominal axial bending stress at the door height (hand check, 415 MNm)


def dist_door(z, y):
    dy = y - DOOR_YC
    if abs(dy) <= HS:
        return abs(z) - W2
    cy = DOOR_YC + math.copysign(HS, dy)
    return math.hypot(z, y - cy) - W2


def load(job):
    d = {}
    with open(os.path.join(RES, 'fat_door_%s.csv' % job)) as f:
        for r in csv.DictReader(f):
            n = int(r['node'])
            s11, s22, s12 = float(r['S11_hoop_MPa']), float(r['S22_axial_MPa']), SG * float(r['S12_MPa'])
            c = 0.5 * (s11 + s22)
            rr = math.sqrt((0.5 * (s11 - s22)) ** 2 + s12 ** 2)
            smax = max(abs(c + rr), abs(c - rr))          # largest principal magnitude on this surface
            z, y = float(r['z_mm']), float(r['y_mm'])
            if n not in d or smax > d[n][2]:
                d[n] = (z, y, smax)
    a = np.array(list(d.values()))
    return a[:, 0], a[:, 1], a[:, 2]


def outline():
    t1 = np.linspace(0, math.pi, 60)
    zt = W2 * np.cos(t1); yt = DOOR_YC + HS + W2 * np.sin(t1)
    zb = -W2 * np.cos(t1); yb = DOOR_YC - HS - W2 * np.sin(t1)
    z = np.concatenate([zt, [-W2, -W2], zb, [W2, W2]])
    y = np.concatenate([yt, [DOOR_YC + HS, DOOR_YC - HS], yb, [DOOR_YC - HS, DOOR_YC + HS]])
    return z, y


PANELS = [('DOOR_FAT_fine4', 'Bare door, wind 0° (door on the bending side)'),
          ('DOORFR_FAT_fine4', 'Door + frame, wind 0°'),
          ('DOOR_FAT_fine4_Z', 'Bare door, wind 90° (door near the neutral axis)'),
          ('DOORFR_FAT_fine4_Z', 'Door + frame, wind 90°')]
VMAX = 400.0
levels = np.linspace(0, VMAX, 21)
fig, axs = plt.subplots(2, 2, figsize=(11, 13.2))
oz, oy = outline()
for ax, (job, title) in zip(axs.flat, PANELS):
    z, y, s = load(job)
    tri = mtri.Triangulation(z, y)
    cz = z[tri.triangles].mean(axis=1); cy = y[tri.triangles].mean(axis=1)
    mask = np.array([dist_door(a, b) < 0 for a, b in zip(cz, cy)])
    tri.set_mask(mask)
    cf = ax.tricontourf(tri, np.clip(s, 0, VMAX * 0.999), levels=levels, cmap='turbo')
    ax.fill(oz, oy, color='white', zorder=3)
    ax.plot(oz, oy, 'k-', lw=1.6 if 'FR' not in job else 4.0, zorder=4)
    i = int(np.argmax(s))
    ax.plot(z[i], y[i], 'wo', ms=9, mec='k', zorder=5)
    ax.set_title('%s\npeak %.0f MPa = %.1f x nominal (white dot)' % (title, s[i], s[i] / NOM), fontsize=11.5)
    ax.set_aspect('equal')
    ax.set_xlim(-1050, 1050); ax.set_ylim(1800, 5200)
    ax.set_xlabel('around the tower z (mm)'); ax.set_ylabel('height above base (mm)')
    print(job, 'nodes', len(s), 'peak %.1f at z=%.0f y=%.0f' % (s[i], z[i], y[i]))
fig.subplots_adjust(left=0.08, right=0.98, top=0.915, bottom=0.11, hspace=0.24, wspace=0.28)
cax = fig.add_axes([0.15, 0.045, 0.7, 0.018])
cb = fig.colorbar(cf, cax=cax, orientation='horizontal', ticks=np.arange(0, VMAX + 1, 50))
cb.set_label('largest principal stress magnitude, worse shell surface (MPa), base moment 415 MNm')
fig.suptitle('Case 03 tower door: stress around the opening, same scale in all four pictures\n'
             'linear shell model, 10 mm door-edge mesh; thick black line = assumed 300 x 80 mm frame',
             fontsize=12.5)
os.makedirs(OUT, exist_ok=True)
p = os.path.join(OUT, 'chart_L22_door_compare.png')
fig.savefig(p, dpi=130)
print('saved', p)
