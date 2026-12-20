"""Waffle chart: how a country's electricity is generated, as 100 squares of one percent each."""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

sources = [("Wind", 34, "#0072B2"), ("Gas", 27, "#D55E00"), ("Nuclear", 15, "#E69F00"), ("Solar", 12, "#F0E442"), ("Hydro and other", 12, "#b5b5b5")]
assert sum(v for _, v, _ in sources) == 100
cells = [colour for _, v, colour in sources for _ in range(v)]          # one cell per percentage point

fig, ax = plt.subplots(figsize=(7.2, 4.2), dpi=100)
for i, colour in enumerate(cells):
    col, row = divmod(i, 10)                                            # fill column by column, bottom to top
    ax.add_patch(plt.Rectangle((col, row), 0.9, 0.9, facecolor=colour, edgecolor="none"))
ax.legend(handles=[plt.Rectangle((0, 0), 1, 1, color=c, label=f"{n}: {v}%") for n, v, c in sources], loc="center left",
          bbox_to_anchor=(1.02, 0.5), frameon=False, fontsize=10)
ax.set_xlim(-0.1, 10); ax.set_ylim(-0.1, 10); ax.set_aspect("equal"); ax.axis("off")
ax.set_title("Wind makes a third of the electricity", fontsize=12, fontweight="bold", loc="left")
fig.tight_layout()
fig.text(0.995, 0.008, "Source: invented sample data", ha="right", va="bottom", fontsize=7, color="#777")
fig.savefig("waffle.png"); print("wrote waffle.png")
