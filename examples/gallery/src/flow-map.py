"""Flow map: daily commuters into the island's main town from the other eight, line width for the number of people."""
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
HUB = names.index("Southbank")
commuters = {"Northgate": 2100, "Harbour": 7400, "Eastfield": 1800, "Westmoor": 900, "Millbrook": 9800, "Larkhill": 5200, "Ashby": 3900, "Fenwick": 600}

fig, ax = plt.subplots(figsize=(7.2, 4.2), dpi=100)
ax.imshow(np.where(land, 1.0, np.nan), extent=(0, W, 0, 1), origin="lower", cmap="Greys", vmin=0, vmax=6)
ax.contour(gx * W, gy, np.where(land, region, -1), levels=np.arange(-0.5, len(names)), colors="white", linewidths=1)
t = np.linspace(0, 1, 40)
end = seeds[HUB] * [W, 1]
for name, v in commuters.items():
    start = seeds[names.index(name)] * [W, 1]
    mid = (start + end) / 2 + 0.18 * np.array([-(end - start)[1], (end - start)[0]])          # bend each line a little to one side
    curve = np.outer((1 - t) ** 2, start) + np.outer(2 * (1 - t) * t, mid) + np.outer(t ** 2, end)
    ax.plot(curve[:, 0], curve[:, 1], color="#D55E00", linewidth=v / 900, alpha=0.75, solid_capstyle="round")   # width proportional to the flow
    ax.text(start[0], start[1] + 0.035, f"{name} {v:,}", ha="center", fontsize=7.5)
ax.scatter(seeds[:, 0] * W, seeds[:, 1], s=14, color="#222", zorder=3)
ax.text(end[0], end[1] - 0.075, "Southbank", ha="center", fontsize=9, fontweight="bold")
ax.set_aspect("equal"); ax.axis("off")
ax.set_title("Most commuters to Southbank come from Millbrook and Harbour", fontsize=12, fontweight="bold", loc="left")
fig.tight_layout()
fig.text(0.995, 0.008, "Source: invented sample data", ha="right", va="bottom", fontsize=7, color="#777")
fig.savefig("flow-map.png"); print("wrote flow-map.png")
