"""Sunburst: the same household spending as two rings, categories inside and items outside."""
import math
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

spend = {"Housing": {"Rent": 1150, "Energy": 160, "Water": 45}, "Food": {"Groceries": 520, "Eating out": 210, "Coffee": 60},
         "Transport": {"Car": 280, "Rail": 120, "Bike": 25}, "Fun": {"Holidays": 230, "Streaming": 40, "Books": 35}}
PALETTE = {"Housing": "#0072B2", "Food": "#E69F00", "Transport": "#009E73", "Fun": "#CC79A7"}
total = sum(sum(d.values()) for d in spend.values())

fig, ax = plt.subplots(figsize=(7.2, 4.2), dpi=100, subplot_kw={"projection": "polar"})
start = 0.0
for g, items in spend.items():
    span = 2 * math.pi * sum(items.values()) / total              # angle = share of the whole
    ax.bar(start, 1, width=span, bottom=1, align="edge", color=PALETTE[g], edgecolor="white", linewidth=1.5)
    ax.text(start + span / 2, 1.5, g, ha="center", va="center", fontsize=8.5, color="white", fontweight="bold")
    child = start
    for name, v in items.items():
        cspan = 2 * math.pi * v / total
        ax.bar(child, 1, width=cspan, bottom=2, align="edge", color=PALETTE[g], alpha=0.6, edgecolor="white", linewidth=1)
        if cspan > 0.16:
            ax.text(child + cspan / 2, 2.5, name, ha="center", va="center", fontsize=7.5)
        child += cspan
    start += span
ax.text(0, 0, f"{total:,}\na month", ha="center", va="center", fontsize=10, fontweight="bold")
ax.set_theta_offset(math.pi / 2); ax.set_theta_direction(-1)
ax.set_ylim(0, 3); ax.axis("off")
fig.suptitle("Housing is nearly half the budget, and most of that is rent", fontsize=12, fontweight="bold", x=0.02, ha="left")
fig.tight_layout()
fig.text(0.995, 0.008, "Source: invented sample data", ha="right", va="bottom", fontsize=7, color="#777")
fig.savefig("sunburst.png"); print("wrote sunburst.png")
