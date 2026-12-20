"""Chord diagram: yearly moves between five regions; a ribbon is as wide at each end as the flow leaving that end."""
import math
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import PathPatch, Wedge
from matplotlib.path import Path

names = ["North", "East", "South", "West", "Centre"]
PALETTE = ["#0072B2", "#E69F00", "#009E73", "#CC79A7", "#D55E00"]
flow = np.array([[0, 12, 8, 5, 30], [10, 0, 14, 4, 22], [6, 9, 0, 11, 25], [4, 3, 9, 0, 16], [14, 12, 18, 9, 0]], dtype=float)   # rows send, columns receive (thousand)
GAP = math.radians(4)
totals = flow.sum(axis=1) + flow.sum(axis=0)                            # an arc's length = everything in plus everything out
unit = (2 * math.pi - GAP * len(names)) / totals.sum()

fig, ax = plt.subplots(figsize=(7.2, 4.2), dpi=100)
start, ends = 0.0, {}
for i, name in enumerate(names):
    a = start
    for j in range(len(names)):                                         # reserve a slice of the arc for each outflow, then each inflow
        if i != j:
            ends[(i, j, "out")] = (a, a + flow[i, j] * unit); a += flow[i, j] * unit
    for j in range(len(names)):
        if i != j:
            ends[(j, i, "in")] = (a, a + flow[j, i] * unit); a += flow[j, i] * unit
    ax.add_patch(Wedge((0, 0), 1.08, math.degrees(start), math.degrees(a), width=0.08, color=PALETTE[i]))
    mid = (start + a) / 2
    ax.text(1.2 * math.cos(mid), 1.2 * math.sin(mid), f"{name}\n{totals[i]:.0f}", ha="center", va="center", fontsize=9)
    start = a + GAP


def point(t):
    return (math.cos(t), math.sin(t))


for i in range(len(names)):
    for j in range(len(names)):
        if i == j:
            continue
        (a0, a1), (b0, b1) = ends[(i, j, "out")], ends[(i, j, "in")]
        verts = [point(a0), (0, 0), point(b1), point(b0), (0, 0), point(a1), point(a0)]       # two quadratic curves through the centre
        codes = [Path.MOVETO, Path.CURVE3, Path.CURVE3, Path.LINETO, Path.CURVE3, Path.CURVE3, Path.CLOSEPOLY]
        big = flow[i, j] >= 22
        ax.add_patch(PathPatch(Path(verts, codes), facecolor=PALETTE[i], alpha=0.75 if big else 0.22, linewidth=0))
ax.set_xlim(-2.6, 2.6); ax.set_ylim(-1.38, 1.38); ax.set_aspect("equal"); ax.axis("off")
ax.set_title("The three biggest flows all run into the Centre", fontsize=12, fontweight="bold", loc="left")
fig.tight_layout()
fig.text(0.995, 0.008, "Source: invented sample data", ha="right", va="bottom", fontsize=7, color="#777")
fig.savefig("chord.png"); print("wrote chord.png")
