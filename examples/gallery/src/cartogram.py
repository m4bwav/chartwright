"""Cartogram (Dorling): each district of the island becomes a circle sized by residents and coloured by solar share."""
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
people = np.array([40, 95, 26, 18, 60, 22, 12, 110, 8])                         # thousand residents: sets the area
solar = np.array([8.0, 12.5, 21.0, 6.5, 15.0, 24.5, 11.0, 28.0, 9.5])           # percent of homes: sets the colour
radius = 0.021 * np.sqrt(people)                                                # area proportional to residents
pos = seeds * [W, 1]
for _ in range(400):                                                            # push overlapping circles apart, pull each toward its town
    for i in range(len(pos)):
        for j in range(i + 1, len(pos)):
            d = pos[j] - pos[i]
            dist = np.hypot(*d) or 1e-6
            overlap = radius[i] + radius[j] + 0.008 - dist
            if overlap > 0:
                pos[i] -= d / dist * overlap / 2; pos[j] += d / dist * overlap / 2
    pos += 0.02 * (seeds * [W, 1] - pos)

fig, (left, ax) = plt.subplots(1, 2, figsize=(7.2, 4.2), dpi=100, gridspec_kw={"width_ratios": [1, 1.25]})
left.imshow(np.where(land, solar[region], np.nan), extent=(0, W, 0, 1), origin="lower", cmap="Blues", vmin=5, vmax=30)
left.contour(gx * W, gy, np.where(land, region, -1), levels=np.arange(-0.5, len(names)), colors="white", linewidths=0.8)
left.set_title("by land area", fontsize=9, color="#555"); left.set_aspect("equal"); left.axis("off")
cmap = plt.get_cmap("Blues")
for name, (x, y), r, v in zip(names, pos, radius, solar):
    ax.add_patch(plt.Circle((x, y), r, facecolor=cmap((v - 5) / 25), edgecolor="white"))
    if r > 0.09:
        ax.text(x, y, f"{name}\n{v:g}%", ha="center", va="center", fontsize=7.5, color="white" if v > 17 else "#222")
ax.set_title("by residents", fontsize=9, color="#555")
ax.set_xlim(-0.05, W + 0.05); ax.set_ylim(-0.12, 1.12); ax.set_aspect("equal"); ax.axis("off")
fig.suptitle("Sized by people, the island is mostly Southbank and Harbour", fontsize=12, fontweight="bold", x=0.02, ha="left")
fig.tight_layout()
fig.text(0.995, 0.008, "Source: invented sample data", ha="right", va="bottom", fontsize=7, color="#777")
fig.savefig("cartogram.png"); print("wrote cartogram.png")
