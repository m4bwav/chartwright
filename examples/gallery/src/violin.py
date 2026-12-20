"""Violin plot: exam scores in three classes, the width of each shape showing how many students scored there."""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

rng = np.random.default_rng(14)
classes = {"Class A": rng.normal(68, 8, 80), "Class B": np.concatenate([rng.normal(52, 5, 40), rng.normal(80, 5, 40)]),
           "Class C": rng.normal(66, 14, 80)}
PALETTE = ["#0072B2", "#E69F00", "#009E73"]

fig, ax = plt.subplots(figsize=(7.2, 4.2), dpi=100)
parts = ax.violinplot([np.clip(v, 20, 100) for v in classes.values()], showmedians=True, showextrema=False, widths=0.8)
for body, colour in zip(parts["bodies"], PALETTE):
    body.set_facecolor(colour); body.set_alpha(0.65); body.set_edgecolor("none")
parts["cmedians"].set_color("#222")
for i, v in enumerate(classes.values(), start=1):
    q1, q3 = np.quantile(v, [0.25, 0.75])
    ax.vlines(i, q1, q3, color="#222", linewidth=4)
ax.set_xticks(range(1, len(classes) + 1), list(classes))
ax.set_ylabel("exam score")
ax.spines[["top", "right"]].set_visible(False)
ax.grid(axis="y", alpha=0.3)
ax.set_title("Similar medians, different shapes: class B splits into two groups", fontsize=12, fontweight="bold", loc="left")
fig.tight_layout()
fig.text(0.995, 0.008, "Source: invented sample data", ha="right", va="bottom", fontsize=7, color="#777")
fig.savefig("violin.png"); print("wrote violin.png")
