"""IEA 15 MW tower frequencies (step 4) against the rotor bands - LinkedIn chart, 1080 x 1350. Python 3 + matplotlib."""
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle, Polygon

INK, INK2, GRID = '#191919', '#5f5f5f', '#e6e6e6'
BLUE, GREY, RED = '#257de0', '#8c8c8c', '#ec4647'
BAND, SAFE = '#fbdede', '#eaf3fd'
plt.rcParams.update({'font.family': 'DejaVu Sans'})

rpm = (5.0, 7.56)
p1 = (rpm[0] / 60.0, rpm[1] / 60.0)
p3 = (3 * p1[0], 3 * p1[1])
XMIN, XMAX = 0.05, 0.40
rows = [  # label, sub-label, frequency, colour, note, drawing
    ('Tower alone', 'fixed at its base (z = 15 m)', 0.2401, GREY, 'only 4 % below 3P', 'tower'),
    ('Tower + monopile', 'clamped at the seabed\n(z = −30 m)', 0.1792, BLUE, '42 % above 1P,\n28 % below 3P', 'mono'),
    ('NREL report', 'foundation as designed', 0.170, INK, 'reference', 'none'),
]

fig = plt.figure(figsize=(10.8, 13.5), dpi=100)
fig.text(0.05, 0.952, 'The foundation moves the tower', fontsize=28, fontweight='bold', color=INK)
fig.text(0.05, 0.912, 'away from the blade-passing band', fontsize=28, fontweight='bold', color=BLUE)
fig.text(0.05, 0.868, 'First bending frequency of the IEA 15 MW wind turbine tower (Abaqus shell model,\n'
         '1017 t rotor and nacelle on top) compared with the rotor speed bands', fontsize=14.5, color=INK2)

# ---- band header ----
hx = fig.add_axes([0.40, 0.775, 0.56, 0.06])
hx.set_xlim(XMIN, XMAX)
hx.set_ylim(0, 1)
hx.axis('off')
hx.text((p1[0] + p1[1]) / 2, 0.55, 'Rotor\nspeed\n(1P)', ha='center', va='center', fontsize=13, color=RED, fontweight='bold')
hx.text((p1[1] + p3[0]) / 2, 0.55, 'Safe window', ha='center', va='center', fontsize=13, color=BLUE, fontweight='bold')
hx.text((p3[0] + p3[1]) / 2, 0.55, 'Blade\npassing (3P)', ha='center', va='center', fontsize=13, color=RED, fontweight='bold')

lane_h, top = 0.19, 0.765
for i, (lab, sub, f, col, note, draw) in enumerate(rows):
    y0 = top - (i + 1) * lane_h
    # left: small drawing + labels
    ic = fig.add_axes([0.04, y0 + 0.01, 0.08, lane_h - 0.02])
    ic.set_xlim(-1, 1)
    ic.set_ylim(-50, 150)
    ic.axis('off')
    if draw in ('tower', 'mono'):
        ic.add_patch(Polygon([[-0.42, 15], [0.42, 15], [0.27, 144], [-0.27, 144]], closed=True, color=col))
        ic.add_patch(Rectangle((-0.55, 144), 0.85, 7, color=col))                       # nacelle
        if draw == 'mono':
            ic.add_patch(Rectangle((-0.42, -30), 0.84, 45, color=col, alpha=0.75))      # monopile
            ic.add_patch(Rectangle((-1, -30), 2, 30, color='#cfe3f7', zorder=0))         # sea
            ic.plot([-1, 1], [-30, -30], color='#8a6d3b', lw=4)                         # seabed
        else:
            ic.plot([-0.7, 0.7], [15, 15], color=INK2, lw=4)
            for k in range(6):
                ic.plot([-0.7 + 0.25 * k, -0.55 + 0.25 * k], [15, 5], color=INK2, lw=1.5)
    fig.text(0.13, y0 + lane_h * 0.60, lab, fontsize=17, fontweight='bold', color=INK, va='center')
    fig.text(0.13, y0 + lane_h * 0.43, sub, fontsize=12, color=INK2, va='center')

    # right: lane with bands and the point
    ax = fig.add_axes([0.40, y0 + 0.02, 0.56, lane_h - 0.04])
    ax.set_xlim(XMIN, XMAX)
    ax.set_ylim(0, 1)
    ax.add_patch(Rectangle((XMIN, 0), XMAX - XMIN, 1, color='#f3f3f3', lw=0))
    ax.add_patch(Rectangle((p1[0], 0), p1[1] - p1[0], 1, color=BAND, lw=0))
    ax.add_patch(Rectangle((p3[0], 0), p3[1] - p3[0], 1, color=BAND, lw=0))
    ax.add_patch(Rectangle((p1[1], 0), p3[0] - p1[1], 1, color=SAFE, lw=0))
    for xv in (p1[0], p1[1], p3[0], p3[1]):
        ax.axvline(xv, color='white', lw=1.5)
    ax.plot([f], [0.5], 'o', ms=26, color=col, mec='white', mew=3, zorder=4)
    right = f > 0.2
    ax.text(f + (-0.012 if right else 0.012), 0.66, '%.3f Hz' % f, ha='right' if right else 'left', va='bottom',
            fontsize=19, fontweight='bold', color=col)
    ax.text(f + (-0.012 if right else 0.012), 0.36, note, ha='right' if right else 'left', va='top',
            fontsize=12.5, color=INK2 if col != RED else RED)
    for s in ax.spines.values():
        s.set_visible(False)
    ax.set_yticks([])
    if i < len(rows) - 1:
        ax.set_xticks([])
    else:
        ax.set_xticks([0.1, 0.15, 0.2, 0.25, 0.3, 0.35, 0.4])
        ax.tick_params(colors=INK2, labelsize=13, length=0, pad=8)
        ax.set_xlabel('Frequency (Hz)', fontsize=15, color=INK, labelpad=10)

fig.text(0.05, 0.085, 'How it was checked', fontsize=14, fontweight='bold', color=INK)
fig.text(0.05, 0.022,
         '• A beam model of the same structure gives the same frequency within 0.5 %; two meshes give identical values.\n'
         '• Our seabed is fully clamped (no soil, no water moving with the pile), so the value is 5 % above the report.\n'
         '• Rotor 5.0–7.56 rpm (NREL/TP-5000-75698). Nacelle rotary inertia estimated (about 2 % effect).',
         fontsize=11.5, color=INK2, linespacing=1.55)
fig.savefig('chart_iea_frequencies.png')
print('ok')
