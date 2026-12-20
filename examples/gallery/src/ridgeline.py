"""Ridgeline plot: the distribution of daily high temperatures for each month, one ridge per month."""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

rng = np.random.default_rng(2)
months = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
means = [6, 7, 10, 14, 18, 22, 25, 24, 20, 15, 10, 7]
spread = [3.2, 3.4, 3.6, 3.8, 3.6, 3.2, 2.8, 2.9, 3.3, 3.6, 3.4, 3.2]
grid = np.linspace(-6, 36, 240)
OVERLAP = 2.2                                                           # ridge height in row units


def kde(values, xs):
    h = 1.06 * values.std() * values.size ** -0.2
    return np.exp(-0.5 * ((xs[:, None] - values[None, :]) / h) ** 2).sum(axis=1) / (values.size * h * np.sqrt(2 * np.pi))


fig, ax = plt.subplots(figsize=(7.2, 4.2), dpi=100)
colours = plt.get_cmap("coolwarm")
for i, (name, mu, sd) in enumerate(zip(months, means, spread)):
    d = kde(rng.normal(mu, sd, 30), grid)
    base = len(months) - 1 - i                                          # January on top
    ax.fill_between(grid, base, base + d / d.max() * OVERLAP, color=colours((mu - 4) / 23), alpha=0.9,
                    linewidth=0.8, edgecolor="white", zorder=i)
ax.set_yticks([len(months) - 1 - i for i in range(len(months))], months)
ax.set_xlabel("daily high (degrees C)")
ax.set_ylim(-0.2, len(months) + 1.6)
ax.spines[["top", "right", "left"]].set_visible(False)
ax.tick_params(axis="y", length=0)
ax.grid(axis="x", alpha=0.3)
ax.set_title("Summer days are warmer and vary less than spring days", fontsize=12, fontweight="bold", loc="left")
fig.tight_layout()
fig.text(0.995, 0.008, "Source: invented sample data", ha="right", va="bottom", fontsize=7, color="#777")
fig.savefig("ridgeline.png"); print("wrote ridgeline.png")
