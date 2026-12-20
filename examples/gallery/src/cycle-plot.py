"""Cycle plot: one small line per quarter across five years, with each quarter's mean."""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

BLUE, GREY = "#2a78d6", "#8a8a8a"
years = [2022, 2023, 2024, 2025, 2026]
sales = {"Q1": [42, 44, 47, 49, 53], "Q2": [55, 56, 58, 57, 60], "Q3": [61, 60, 58, 55, 52], "Q4": [78, 83, 89, 96, 104]}

fig, ax = plt.subplots(figsize=(7.2, 4.2), dpi=100)
ticks = []
for i, (q, vals) in enumerate(sales.items()):
    xs = [i * (len(years) + 1) + j for j in range(len(years))]
    mean = sum(vals) / len(vals)
    ax.plot(xs, vals, color=BLUE, marker="o", markersize=4, linewidth=2)
    ax.hlines(mean, xs[0], xs[-1], color=GREY, linewidth=1.2, linestyle="--")
    ticks.append((xs[len(xs) // 2], f"{q}\nmean {mean:.0f}"))
ax.set_xticks([t for t, _ in ticks], [label for _, label in ticks])
ax.set_xlabel(f"each line runs {years[0]} to {years[-1]}; the dashed line is that quarter's mean")
ax.set_ylabel("sales (thousand)")
ax.set_ylim(0, 115)
ax.spines[["top", "right"]].set_visible(False)
ax.grid(axis="y", alpha=0.3)
ax.set_title("Fourth quarters keep growing; third quarters are slipping", fontsize=12, fontweight="bold", loc="left")
fig.tight_layout()
fig.text(0.995, 0.008, "Source: invented sample data", ha="right", va="bottom", fontsize=7, color="#777")
fig.savefig("cycle-plot.png"); print("wrote cycle-plot.png")
