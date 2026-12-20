"""Gauge: one value, a disk that is 72% full, shown as a needle on a half-circle with three ranges."""
import math
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Wedge

value, lo, hi = 72, 0, 100
ranges = [(0, 60, "#009E73"), (60, 85, "#E69F00"), (85, 100, "#D55E00")]


def angle(v):
    return 180 - 180 * (v - lo) / (hi - lo)                             # lo at the left (180 degrees), hi at the right (0)


fig, ax = plt.subplots(figsize=(7.2, 4.2), dpi=100)
for a, b, colour in ranges:
    ax.add_patch(Wedge((0, 0), 1.0, angle(b), angle(a), width=0.28, facecolor=colour, edgecolor="white", linewidth=2))
t = math.radians(angle(value))
ax.plot([0, 0.82 * math.cos(t)], [0, 0.82 * math.sin(t)], color="#222", linewidth=3, solid_capstyle="round")
ax.add_patch(plt.Circle((0, 0), 0.05, color="#222"))
for v in (0, 60, 85, 100):
    a = math.radians(angle(v))
    ax.text(1.1 * math.cos(a), 1.1 * math.sin(a), f"{v}%", ha="center", va="center", fontsize=9, color="#555")
ax.text(0, -0.3, f"{value}% full", ha="center", va="center", fontsize=20, fontweight="bold")
ax.text(0, -0.5, "green below 60%, amber to 85%, red above", ha="center", va="center", fontsize=9, color="#555")
ax.set_xlim(-1.3, 1.3); ax.set_ylim(-0.62, 1.22); ax.set_aspect("equal"); ax.axis("off")
ax.set_title("The disk is in the amber range", fontsize=12, fontweight="bold", loc="left")
fig.tight_layout()
fig.text(0.995, 0.008, "Source: invented sample data", ha="right", va="bottom", fontsize=7, color="#777")
fig.savefig("gauge.png"); print("wrote gauge.png")
