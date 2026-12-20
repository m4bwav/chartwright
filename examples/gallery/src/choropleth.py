"""Choropleth map: the share of homes with solar panels in the nine districts of an invented island."""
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
solar = np.array([8.0, 12.5, 21.0, 6.5, 15.0, 24.5, 11.0, 28.0, 9.5])           # percent of homes: a rate, not a count

fig, ax = plt.subplots(figsize=(7.2, 4.2), dpi=100)
img = ax.imshow(np.where(land, solar[region], np.nan), extent=(0, W, 0, 1), origin="lower", cmap="Blues", vmin=5, vmax=30)
ax.contour(gx * W, gy, np.where(land, region, -1), levels=np.arange(-0.5, len(names)), colors="white", linewidths=1)
for name, (x, y), v in zip(names, seeds, solar):
    ax.text(x * W, y, f"{name}\n{v:g}%", ha="center", va="center", fontsize=7.5, color="white" if v > 17 else "#222")
fig.colorbar(img, ax=ax, label="homes with solar panels (%)", shrink=0.8)
ax.set_aspect("equal"); ax.axis("off")
ax.set_title("Solar panels are most common on the south and east coasts", fontsize=12, fontweight="bold", loc="left")
fig.tight_layout()
fig.text(0.995, 0.008, "Source: invented sample data", ha="right", va="bottom", fontsize=7, color="#777")
fig.savefig("choropleth.png"); print("wrote choropleth.png")
