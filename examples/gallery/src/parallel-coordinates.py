"""Parallel coordinates: eight laptops across five measures, each rescaled to its own axis."""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

dims = ["Price ($)", "Weight (kg)", "Battery (h)", "Screen (in)", "Score"]
rows = {"Aero 13": [1299, 1.1, 18, 13.3, 86], "Aero 15": [1599, 1.5, 15, 15.0, 88], "Brick 17": [1899, 2.9, 6, 17.3, 91],
        "Budget 14": [499, 1.7, 8, 14.0, 61], "Budget 15": [549, 2.0, 7, 15.6, 63], "Slate 12": [899, 0.9, 12, 12.4, 72],
        "Studio 16": [2199, 2.1, 11, 16.0, 94], "Value 14": [749, 1.4, 13, 14.0, 78]}
HIGHLIGHT = "Value 14"

lo = [min(r[i] for r in rows.values()) for i in range(len(dims))]
hi = [max(r[i] for r in rows.values()) for i in range(len(dims))]
fig, ax = plt.subplots(figsize=(7.2, 4.2), dpi=100)
for name, vals in rows.items():
    ys = [(v - a) / (b - a) for v, a, b in zip(vals, lo, hi)]   # min-max scaling per axis
    on = name == HIGHLIGHT
    ax.plot(range(len(dims)), ys, color="#2a78d6" if on else "#b5b5b5", linewidth=2.5 if on else 1.2, zorder=3 if on else 2)
    if on:
        ax.text(len(dims) - 1 + 0.05, ys[-1], name, color="#2a78d6", va="center", fontsize=9, fontweight="bold")
for i in range(len(dims)):
    ax.axvline(i, color="#333", linewidth=1)
    ax.text(i, -0.05, f"{lo[i]:g}", ha="center", va="top", fontsize=8, color="#555")
    ax.text(i, 1.05, f"{hi[i]:g}", ha="center", va="bottom", fontsize=8, color="#555")
ax.set_xticks(range(len(dims)), dims)
ax.xaxis.tick_top()
ax.tick_params(axis="x", pad=16, length=0)
ax.set_yticks([])
ax.set_xlim(-0.2, len(dims) - 0.4)
ax.set_ylim(-0.14, 1.14)
ax.spines[["top", "right", "left", "bottom"]].set_visible(False)
fig.suptitle("Value 14 is light and long-lasting for its price", fontsize=12, fontweight="bold", x=0.02, ha="left")
fig.tight_layout()
fig.text(0.995, 0.008, "Source: invented sample data", ha="right", va="bottom", fontsize=7, color="#777")
fig.savefig("parallel-coordinates.png"); print("wrote parallel-coordinates.png")
