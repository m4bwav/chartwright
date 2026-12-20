"""Hexbin plot: 20,000 taxi trips by distance and fare, counted in hexagonal bins."""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

rng = np.random.default_rng(6)
n = 20000
distance = rng.gamma(2.2, 1.6, n) + 0.3                                 # kilometres
fare = 3.0 + 1.9 * distance + rng.normal(0, 1.2 + 0.25 * distance, n)   # currency units

fig, ax = plt.subplots(figsize=(7.2, 4.2), dpi=100)
hb = ax.hexbin(distance, fare, gridsize=32, extent=(0, 14, 0, 34), cmap="Blues", mincnt=1, linewidths=0.2)
fig.colorbar(hb, ax=ax, label="trips in the hexagon")
ax.set_xlabel("distance (km)")
ax.set_ylabel("fare")
ax.spines[["top", "right"]].set_visible(False)
ax.set_title("Most trips are under 5 km; fares fan out with distance", fontsize=12, fontweight="bold", loc="left")
fig.tight_layout()
fig.text(0.995, 0.008, "Source: invented sample data", ha="right", va="bottom", fontsize=7, color="#777")
fig.savefig("hexbin.png"); print("wrote hexbin.png")
