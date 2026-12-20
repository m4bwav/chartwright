"""Bubble map: the population of nine towns on an invented island, circle area for people."""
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
people = np.array([40, 95, 26, 18, 60, 22, 12, 110, 8])                         # thousand residents: a count, so area carries it

fig, ax = plt.subplots(figsize=(7.2, 4.2), dpi=100)
ax.imshow(np.where(land, 1.0, np.nan), extent=(0, W, 0, 1), origin="lower", cmap="Greys", vmin=0, vmax=6)
ax.contour(gx * W, gy, np.where(land, region, -1), levels=np.arange(-0.5, len(names)), colors="white", linewidths=1)
ax.scatter(seeds[:, 0] * W, seeds[:, 1], s=people * 30, color="#2a78d6", alpha=0.6, edgecolor="white")    # scatter sizes are areas
for name, (x, y), v in zip(names, seeds, people):
    ax.text(x * W, y, f"{name}\n{v}k", ha="center", va="center", fontsize=7.5, color="#111")
for v in (10, 50, 100):
    ax.scatter([], [], s=v * 30, color="#2a78d6", alpha=0.6, label=f"{v},000")
ax.legend(loc="center left", bbox_to_anchor=(1.0, 0.5), frameon=False, labelspacing=3.0, borderpad=1.4, title="residents")
ax.set_aspect("equal"); ax.axis("off")
ax.set_title("Two towns, Southbank and Harbour, hold half the island", fontsize=12, fontweight="bold", loc="left")
fig.tight_layout()
fig.text(0.995, 0.008, "Source: invented sample data", ha="right", va="bottom", fontsize=7, color="#777")
fig.savefig("bubble-map.png"); print("wrote bubble-map.png")
