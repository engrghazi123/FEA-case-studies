"""Convergence chart for Case 01 (reads results/mesh_study_results.csv)."""
import csv, sys, os
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.ticker import FixedLocator, NullLocator

csv_path = sys.argv[1] if len(sys.argv) > 1 else "results/mesh_study_results.csv"
out = sys.argv[2] if len(sys.argv) > 2 else "results/case01_convergence.png"
rows = [r for r in csv.DictReader(open(csv_path)) if r["status"] == "OK"]
n = [int(r["n_elem_on_quarter_hole"]) for r in rows]
kt = [float(r["Kt_net_FE"]) for r in rows]
pet = float(rows[0]["Kt_net_Peterson"]); hey = float(rows[0]["Kt_net_Heywood"])

BLUE, TXT, TXT2, GRID = "#257de0", "#191919", "#666666", "#e6e6e6"
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 11})
fig, ax = plt.subplots(figsize=(8, 4.8), dpi=200)
for s in ("top", "right"):
    ax.spines[s].set_visible(False)
for s in ("left", "bottom"):
    ax.spines[s].set_color("#bbbbbb")
ax.tick_params(colors=TXT2)
ax.grid(axis="y", color=GRID, lw=0.8)
ax.set_axisbelow(True)

ax.axhline(pet, color=TXT2, lw=1.2, ls=(0, (5, 3)))
ax.axhline(hey, color=TXT2, lw=1.2, ls=(0, (1, 2)))
ax.plot(n, kt, color=BLUE, lw=2, marker="o", ms=7, mec="white", mew=1.5, zorder=3)

ax.set_xscale("log")
ax.xaxis.set_major_locator(FixedLocator(n)); ax.xaxis.set_minor_locator(NullLocator())
ax.set_xticklabels([str(v) for v in n])
ax.set_xlabel("Elements on the quarter hole edge (mesh gets finer →)", color=TXT)
ax.set_ylabel(r"$K_{t,\mathrm{net}}$", color=TXT)
ax.set_ylim(2.49, 2.575)

x_lab = n[-1] * 1.08
ax.text(x_lab, pet - 0.0012, "Peterson %.3f" % pet, color=TXT2, va="top", fontsize=10)
ax.text(x_lab, hey + 0.0012, "Heywood %.3f" % hey, color=TXT2, va="bottom", fontsize=10)
ax.text(x_lab, kt[-1] + 0.0015, "FE %.3f" % kt[-1], color=TXT, va="bottom", fontsize=10, fontweight="bold")
ax.set_xlim(n[0] / 1.2, n[-1] * 2.1)
ax.annotate("coarse mesh: +%.1f %%" % (100 * (kt[0] - pet) / pet), (n[0], kt[0]),
            xytext=(12, 4), textcoords="offset points", color=TXT2, fontsize=10)
ax.annotate("converged: +%.2f %% vs Peterson" % (100 * (kt[-1] - pet) / pet), (n[5], kt[5]),
            xytext=(0, 18), textcoords="offset points", color=TXT2, fontsize=10, ha="center")

fig.suptitle("Plate with a hole (d/W = 0.2): FE stress concentration vs. textbook",
             x=0.02, ha="left", fontsize=13, fontweight="bold", color=TXT)
ax.set_title("Abaqus, CPS8R plane stress, quarter model, 8 meshes", loc="left", color=TXT2, fontsize=10)
fig.tight_layout()
fig.savefig(out, facecolor="white")
print("saved", out)
