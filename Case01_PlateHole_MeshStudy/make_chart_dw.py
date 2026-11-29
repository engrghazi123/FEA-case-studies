"""Case 01 part 2 chart: FE Kt_net vs hole size, against Peterson and Heywood."""
import csv, sys
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

csv_path = sys.argv[1] if len(sys.argv) > 1 else "results_studies/dw_study_v3.csv"
out = sys.argv[2] if len(sys.argv) > 2 else "results_studies/case01_dw_study.png"
chk_path = sys.argv[3] if len(sys.argv) > 3 else "results_studies/dw_mesh_check_v3.csv"
rows = [r for r in csv.DictReader(open(csv_path)) if r["status"] == "OK"]
dw = np.array([float(r["d_over_W"]) for r in rows])
fe = np.array([float(r["Kt_net_FE"]) for r in rows])
ep = np.array([float(r["err_vs_Peterson_pct"]) for r in rows])
eh = np.array([float(r["err_vs_Heywood_pct"]) for r in rows])
try:
    chk = [r for r in csv.DictReader(open(chk_path)) if r["status"] == "OK"]
except IOError:
    chk = []
cdw = np.array([float(r["d_over_W"]) for r in chk]); cfe = np.array([float(r["Kt_net_FE"]) for r in chk])
cep = np.array([float(r["err_vs_Peterson_pct"]) for r in chk])
x = np.linspace(0.0, 0.52, 200)
pet = 3.00 - 3.13 * x + 3.66 * x**2 - 1.53 * x**3
hey = 2.0 + (1.0 - x)**3

BLUE, ORANGE, TXT, TXT2, GRID = "#257de0", "#f47230", "#191919", "#666666", "#e6e6e6"
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 11})
fig, (a1, a2) = plt.subplots(2, 1, figsize=(8, 7), dpi=200, sharex=True,
                             gridspec_kw={"height_ratios": [2.2, 1]})
for ax in (a1, a2):
    for s in ("top", "right"): ax.spines[s].set_visible(False)
    for s in ("left", "bottom"): ax.spines[s].set_color("#bbbbbb")
    ax.tick_params(colors=TXT2); ax.grid(axis="y", color=GRID, lw=0.8); ax.set_axisbelow(True)

a1.plot(x, pet, color=TXT2, lw=1.4, ls=(0, (5, 3)))
a1.plot(x, hey, color=TXT2, lw=1.4, ls=(0, (1, 2)))
a1.plot(dw, fe, ls="none", marker="o", ms=8, color=BLUE, mec="white", mew=1.5, zorder=3)
a1.text(0.527, pet[-1] + 0.01, "Peterson", color=TXT2, fontsize=10, va="center")
a1.text(0.527, hey[-1] - 0.02, "Heywood", color=TXT2, fontsize=10, va="center")
a1.text(dw[1] + 0.012, fe[1] + 0.03, "Abaqus FE", color=BLUE, fontsize=10, fontweight="bold")
if len(chk):
    a1.plot(cdw, cfe, ls="none", marker="o", ms=13, mfc="none", mec=TXT, mew=1.2, zorder=4)
    a1.text(cdw[-1] - 0.012, cfe[-1] - 0.055, "ring: 2x finer mesh", color=TXT2, fontsize=9, ha="right")
a1.set_ylabel(r"$K_{t,\mathrm{net}}$", color=TXT)
a1.set_ylim(2.0, 3.05)
a1.set_title("Abaqus CPS8R plane stress, long plate (L/W = 9), 32 elements on a quarter hole; rings: 2x finer mesh",
             loc="left", color=TXT2, fontsize=10)

a2.axhline(0, color="#999999", lw=0.8)
a2.plot(dw, ep, color=BLUE, lw=2, marker="o", ms=6, mec="white", mew=1.2)
if len(chk):
    a2.plot(cdw, cep, ls="none", marker="o", ms=11, mfc="none", mec=TXT, mew=1.2, zorder=4)
a2.plot(dw, eh, color=ORANGE, lw=2, marker="s", ms=6, mec="white", mew=1.2)
a2.text(dw[-1] + 0.006, ep[-1], "vs Peterson", color=TXT, fontsize=10, va="center")
a2.text(dw[-1] + 0.006, eh[-1], "vs Heywood", color=TXT, fontsize=10, va="center")
a2.set_ylabel("FE − formula (%)", color=TXT)
a2.set_xlabel("Hole diameter / plate width,  d/W", color=TXT)
a2.set_xlim(0.0, 0.6)
a2.set_xticks([0, 0.1, 0.2, 0.3, 0.4, 0.5])

fig.suptitle("Plate with a hole: FE stress concentration vs. textbook formulas",
             x=0.02, ha="left", fontsize=13, fontweight="bold", color=TXT)
fig.tight_layout()
fig.savefig(out, facecolor="white")
print("saved", out)
