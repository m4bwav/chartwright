"""Streamgraph: five music genres' weekly listening hours stacked around a moving centre line."""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

rng = np.random.default_rng(5)
weeks = np.arange(52)
genres = ["Pop", "Rock", "Jazz", "Folk", "Electronic"]
PALETTE = ["#0072B2", "#E69F00", "#009E73", "#D55E00", "#CC79A7"]
peaks = [10, 22, 30, 38, 46]
series = [8 + 26 * np.exp(-((weeks - p) / 7.0) ** 2) + rng.uniform(0, 2, weeks.size) for p in peaks]

fig, ax = plt.subplots(figsize=(7.2, 4.2), dpi=100)
layers = ax.stackplot(weeks, series, baseline="wiggle", colors=PALETTE, linewidth=0.6, edgecolor="white")
for k, name in enumerate(genres):       # label each stream at its widest week
    w = int(np.argmax(series[k]))
    verts = layers[k].get_paths()[0].vertices
    ys = verts[np.isclose(verts[:, 0], w), 1]
    ax.text(w, ys.mean(), name, ha="center", va="center", fontsize=9, color="white", fontweight="bold")
ax.set_yticks([])
ax.set_xlabel("week of the year")
ax.spines[["top", "right", "left"]].set_visible(False)
ax.set_title("Each genre has its season; thickness is hours listened", fontsize=12, fontweight="bold", loc="left")
fig.tight_layout()
fig.text(0.995, 0.008, "Source: invented sample data", ha="right", va="bottom", fontsize=7, color="#777")
fig.savefig("streamgraph.png"); print("wrote streamgraph.png")
