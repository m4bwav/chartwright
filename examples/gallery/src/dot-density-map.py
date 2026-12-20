"""Dot density map: one dot for every 250 residents, placed at random inside each district of an invented island."""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

names = ["Northgate", "Harbour", "Eastfield", "Westmoor", "Millbrook", "Larkhill", "Ashby", "Southbank", "Fenwick"]
seeds = np.array([[0.36, 0.80], [0.62, 0.78], [0.80, 0.55], [0.20, 0.55], [0.48, 0.52], [0.66, 0.30], [0.33, 0.28], [0.50, 0.14], [0.14, 0.30]])
gx, gy = np.meshgrid(np.linspace(0, 1, 480), np.linspace(0, 1, 300))           # an invented island on a pixel grid
theta = np.arctan2(gy - 0.5, gx - 0.5)
coast = 0.44 + 0.04 * np.sin(3 * theta + 1) + 0.025 * np.sin(7 * theta) + 0.015 * np.sin(11 * theta + 2)
land = np.hypot(gx - 0.5, gy - 0.5) < coast
region = np.argmin((gx[..., None] - seeds[:, 0]) ** 2 + (gy[..., None] - seeds[:, 1]) ** 2, axis=2)   # each pixel joins its nearest town
W = 1.5                                                                         # the island is drawn half as wide again as it is tall
people = np.array([40, 95, 26, 18, 60, 22, 12, 110, 8]) * 1000
PER_DOT = 250
rng = np.random.default_rng(17)

fig, ax = plt.subplots(figsize=(7.2, 4.2), dpi=100)
ax.imshow(np.where(land, 1.0, np.nan), extent=(0, W, 0, 1), origin="lower", cmap="Greys", vmin=0, vmax=9)
ax.contour(gx * W, gy, np.where(land, region, -1), levels=np.arange(-0.5, len(names)), colors="white", linewidths=1)
for k, count in enumerate(people):
    cells = np.argwhere(land & (region == k))                                    # the pixels of district k
    # people cluster near the town: weight each pixel by closeness to it, then draw count / PER_DOT pixels
    weight = np.exp(-((gx[cells[:, 0], cells[:, 1]] - seeds[k, 0]) ** 2 + (gy[cells[:, 0], cells[:, 1]] - seeds[k, 1]) ** 2) / 0.012) + 0.03
    pick = cells[rng.choice(len(cells), size=count // PER_DOT, p=weight / weight.sum())]
    ax.scatter((gx[pick[:, 0], pick[:, 1]] + rng.uniform(-0.002, 0.002, len(pick))) * W, gy[pick[:, 0], pick[:, 1]] + rng.uniform(-0.003, 0.003, len(pick)),
               s=1.6, color="#222", linewidth=0)
ax.text(0.02, 0.02, f"1 dot = {PER_DOT} residents", transform=ax.transAxes, fontsize=9, color="#555")
ax.set_aspect("equal"); ax.axis("off")
ax.set_title("People crowd into a few towns; the west is nearly empty", fontsize=12, fontweight="bold", loc="left")
fig.tight_layout()
fig.text(0.995, 0.008, "Source: invented sample data", ha="right", va="bottom", fontsize=7, color="#777")
fig.savefig("dot-density-map.png"); print("wrote dot-density-map.png")
