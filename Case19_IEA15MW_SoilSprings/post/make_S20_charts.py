"""Case 19 (S20) - draws chart_S20_soil_frequency.png in figures/: first natural frequency of the IEA 15 MW tower +
monopile for each foundation model, Abaqus shell model and beam check, with the NREL report value.
Run from the case folder:   python post/make_S20_charts.py   (numpy, matplotlib)"""
import csv, glob, os
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np

CASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RES = os.path.join(CASE, 'results_soil')
FIG = os.path.join(CASE, 'figures')
INK, INK2 = '#191919', '#666666'
C_SH, C_BM, C_REP = '#0b3d91', '#9fc5f8', '#ec4647'
plt.rcParams.update({'font.family': 'DejaVu Sans', 'font.size': 14, 'axes.spines.top': False,
                     'axes.spines.right': False, 'axes.edgecolor': '#b0b0b0', 'xtick.color': INK2, 'ytick.color': INK2})

shell = {}
for f in glob.glob(os.path.join(RES, 'soil_frequencies_*.csv')):
    for r in csv.DictReader(open(f)):
        shell[r['job']] = float(r['f1_Hz'])
beam = {r['job']: float(r['beam_f1_Hz']) for r in csv.DictReader(open(os.path.join(RES, 'beam_frequencies.csv')))}
JOBS = [('SOIL_CLAMP', 'clamped\nat seabed'), ('SOIL_NREL', 'NREL report\nsprings'),
        ('SOIL_PY35', 'p-y springs\n$\\varphi$ 35°'), ('SOIL_PY38', 'p-y springs\n$\\varphi$ 38°'),
        ('SOIL_PY40', 'p-y springs\n$\\varphi$ 40°'), ('SOIL_CLAMP_WATER', 'clamped\n+ water'),
        ('SOIL_PY38_WATER', 'p-y $\\varphi$ 38°\n+ water')]

fig, a = plt.subplots(figsize=(13, 6.5))
x = np.arange(len(JOBS)); w = 0.38
s = [shell[j] for j, _ in JOBS]; b = [beam[j] for j, _ in JOBS]
a.scatter(x, s, s=150, color=C_SH, zorder=3, label='Abaqus shell model')
a.scatter(x, b, s=110, color='white', edgecolor=C_SH, lw=2, zorder=3, label='beam check (numpy)')
for xi, v in zip(x, s):
    a.text(xi + 0.12, v, '%.4f' % v, ha='left', va='center', fontsize=12, color=INK)
a.axhline(0.170, color=C_REP, lw=1.8, ls='--', label='NREL report: 0.170 Hz')
a.set_xticks(x); a.set_xticklabels([l for _, l in JOBS], fontsize=12)
a.set_ylim(0.150, 0.186); a.set_xlim(-0.5, len(JOBS) - 0.3); a.set_ylabel('first natural frequency (Hz)')
a.grid(color='#e6e6e6'); a.legend(frameon=False, fontsize=12, loc='upper right', ncol=3)
a.set_title('Case 19 - IEA 15 MW tower + monopile: how the foundation model changes the first natural frequency',
            loc='left', color=INK, fontsize=14)
fig.tight_layout(); os.makedirs(FIG, exist_ok=True)
fig.savefig(os.path.join(FIG, 'chart_S20_soil_frequency.png'), dpi=150)
print('saved')
