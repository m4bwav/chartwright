"""Raincloud plot: reaction times under three conditions as a half violin, a box and the raw points."""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

rng = np.random.default_rng(21)
groups = {"Rested": rng.normal(310, 30, 60), "Tired": rng.normal(355, 45, 60),
          "Tired + coffee": np.concatenate([rng.normal(315, 25, 40), rng.normal(400, 20, 20)])}
PALETTE = ["#0072B2", "#D55E00", "#009E73"]
grid = np.linspace(200, 480, 200)


def kde(values, xs):
    h = 1.06 * values.std() * values.size ** -0.2                       # Silverman's rule of thumb
    return np.exp(-0.5 * ((xs[:, None] - values[None, :]) / h) ** 2).sum(axis=1) / (values.size * h * np.sqrt(2 * np.pi))


fig, ax = plt.subplots(figsize=(7.2, 4.2), dpi=100)
for i, (name, values) in enumerate(groups.items()):
    d = kde(values, grid)
    ax.fill_between(grid, i + 0.12, i + 0.12 + d / d.max() * 0.38, color=PALETTE[i], alpha=0.6, linewidth=0)   # the cloud
    ax.boxplot(values, positions=[i], vert=False, widths=0.12, showfliers=False, patch_artist=True,
               boxprops={"facecolor": "white", "edgecolor": "#222"}, medianprops={"color": "#222"},
               whiskerprops={"color": "#222"}, capprops={"color": "#222"})
    ax.scatter(values, i - 0.14 - rng.uniform(0, 0.18, values.size), s=9, color=PALETTE[i], alpha=0.8, linewidth=0)  # the rain
ax.set_yticks(range(len(groups)), list(groups))
ax.set_ylim(-0.45, len(groups) - 0.35)
ax.set_xlabel("reaction time (milliseconds)")
ax.spines[["top", "right", "left"]].set_visible(False)
ax.tick_params(axis="y", length=0)
ax.grid(axis="x", alpha=0.3)
ax.set_title("Coffee helps most people, but one group stays slow", fontsize=12, fontweight="bold", loc="left")
fig.tight_layout()
fig.text(0.995, 0.008, "Source: invented sample data", ha="right", va="bottom", fontsize=7, color="#777")
fig.savefig("raincloud.png"); print("wrote raincloud.png")
