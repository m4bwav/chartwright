"""Stat tiles: three headline numbers, each with its change on last month and a twelve-month sparkline."""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

tiles = [("Monthly revenue", "$84.2k", [61, 63, 62, 66, 69, 68, 72, 74, 73, 78, 80, 84.2], True),
         ("Active users", "12,480", [9.1, 9.4, 9.9, 10.2, 10.1, 10.8, 11.2, 11.5, 11.9, 12.0, 12.2, 12.48], True),
         ("Churn", "2.9%", [2.1, 2.2, 2.0, 2.3, 2.4, 2.2, 2.5, 2.6, 2.4, 2.7, 2.8, 2.9], False)]      # False: a rise is bad

fig, axes = plt.subplots(1, 3, figsize=(7.2, 4.2), dpi=100)
for ax, (label, big, series, up_is_good) in zip(axes, tiles):
    change = (series[-1] - series[-2]) / series[-2]                     # change on the previous period
    good = (change >= 0) == up_is_good
    ax.add_patch(plt.Rectangle((0, 0), 1, 1, transform=ax.transAxes, facecolor="#f5f7fa", edgecolor="#d5dbe3"))
    ax.text(0.08, 0.86, label, transform=ax.transAxes, fontsize=10, color="#555")
    ax.text(0.08, 0.62, big, transform=ax.transAxes, fontsize=22, fontweight="bold")
    ax.text(0.08, 0.47, f"{'▲' if change >= 0 else '▼'} {abs(change):.1%} on last month", transform=ax.transAxes, fontsize=9,
            color="#009E73" if good else "#D55E00")
    spark = ax.inset_axes([0.08, 0.08, 0.84, 0.28])
    spark.plot(series, color="#2a78d6", linewidth=1.8)
    spark.scatter([len(series) - 1], [series[-1]], color="#2a78d6", s=18, zorder=3)
    spark.axis("off")
    ax.axis("off")
fig.suptitle("Revenue and users are up; churn is creeping up too", fontsize=12, fontweight="bold", x=0.02, ha="left")
fig.tight_layout()
fig.text(0.995, 0.008, "Source: invented sample data", ha="right", va="bottom", fontsize=7, color="#777")
fig.savefig("stat-tile.png"); print("wrote stat-tile.png")
