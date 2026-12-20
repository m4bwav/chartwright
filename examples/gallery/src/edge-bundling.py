"""Hierarchical edge bundling: imports between 24 source files in four packages, links bent toward their shared parents."""
import math
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

packages = {"api": 6, "core": 7, "store": 5, "ui": 6}
PALETTE = {"api": "#0072B2", "core": "#D55E00", "store": "#009E73", "ui": "#CC79A7"}
rng = np.random.default_rng(9)
leaves, angle, GAP = [], 0.0, 0.22
step = (2 * math.pi - GAP * len(packages)) / sum(packages.values())
centre = {}
for pkg, count in packages.items():
    first = angle
    for i in range(count):
        leaves.append((pkg, f"{pkg}{i + 1}", angle)); angle += step
    centre[pkg] = (first + angle - step) / 2
    angle += GAP
links = [(a, b) for a in range(len(leaves)) for b in range(len(leaves))
         if a < b and rng.random() < (0.30 if {leaves[a][0], leaves[b][0]} in ({"api", "core"}, {"core", "store"}, {"ui", "api"}) else 0.0)]
BETA = 0.85                                                              # bundling strength: 0 = straight lines, 1 = fully bundled


def xy(theta, r=1.0):
    return np.array([r * math.cos(theta), r * math.sin(theta)])


fig, ax = plt.subplots(figsize=(7.2, 4.2), dpi=100)
t = np.linspace(0, 1, 40)[:, None]
for a, b in links:
    (pa, _, ta), (pb, _, tb) = leaves[a], leaves[b]
    p0, p4 = xy(ta), xy(tb)
    ctrl = [p0, xy(centre[pa], 0.55), np.zeros(2), xy(centre[pb], 0.55), p4]      # the path up the hierarchy: leaf, package, root, package, leaf
    ctrl = [BETA * c + (1 - BETA) * (p0 + (p4 - p0) * i / 4) for i, c in enumerate(ctrl)]
    curve = sum(math.comb(4, i) * (1 - t) ** (4 - i) * t ** i * c for i, c in enumerate(ctrl))  # Bezier curve through the control points
    ax.plot(curve[:, 0], curve[:, 1], color=PALETTE[pa], alpha=0.45, linewidth=1)
for pkg, name, theta in leaves:
    x, y = xy(theta)
    ax.scatter(x, y, s=22, color=PALETTE[pkg], zorder=3)
    deg = math.degrees(theta)
    flip = 90 < deg % 360 < 270
    ax.text(*xy(theta, 1.06), name, rotation=deg + (180 if flip else 0), ha="right" if flip else "left", va="center", rotation_mode="anchor", fontsize=7.5)
ax.legend(handles=[plt.Line2D([], [], color=c, marker="o", linestyle="", label=p) for p, c in PALETTE.items()], loc="center left",
          bbox_to_anchor=(1.05, 0.5), frameon=False, title="package")
ax.set_xlim(-1.3, 1.3); ax.set_ylim(-1.3, 1.3); ax.set_aspect("equal"); ax.axis("off")
ax.set_title("core sits between api and store; ui talks only to api", fontsize=12, fontweight="bold", loc="left")
fig.tight_layout()
fig.text(0.995, 0.008, "Source: invented sample data", ha="right", va="bottom", fontsize=7, color="#777")
fig.savefig("edge-bundling.png"); print("wrote edge-bundling.png")
