"""2D density plot: 600 eruptions by duration and waiting time, as filled contours of a kernel density estimate."""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

rng = np.random.default_rng(4)
short = rng.multivariate_normal([2.0, 54], [[0.08, 0.6], [0.6, 30]], 220)      # two clusters of eruptions
long_ = rng.multivariate_normal([4.3, 80], [[0.16, 0.9], [0.9, 34]], 380)
pts = np.vstack([short, long_])
gx, gy = np.meshgrid(np.linspace(1, 5.6, 120), np.linspace(35, 100, 120))
hx, hy = pts[:, 0].std() * len(pts) ** (-1 / 6), pts[:, 1].std() * len(pts) ** (-1 / 6)   # Scott's rule, one bandwidth per axis
z = np.zeros_like(gx)
for x, y in pts:                                                               # sum of Gaussian bumps, one per point
    z += np.exp(-0.5 * (((gx - x) / hx) ** 2 + ((gy - y) / hy) ** 2))
z /= len(pts) * 2 * np.pi * hx * hy

fig, ax = plt.subplots(figsize=(7.2, 4.2), dpi=100)
filled = ax.contourf(gx, gy, z, levels=8, cmap="Blues")
ax.scatter(pts[:, 0], pts[:, 1], s=3, color="#222", alpha=0.25, linewidth=0)
fig.colorbar(filled, ax=ax, label="estimated density")
ax.set_xlabel("eruption length (minutes)")
ax.set_ylabel("wait before it (minutes)")
ax.spines[["top", "right"]].set_visible(False)
ax.set_title("Eruptions come in two kinds: short after short waits, long after long", fontsize=11, fontweight="bold", loc="left")
fig.tight_layout()
fig.text(0.995, 0.008, "Source: invented sample data", ha="right", va="bottom", fontsize=7, color="#777")
fig.savefig("density-2d.png"); print("wrote density-2d.png")
