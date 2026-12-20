"""Timeline: eight dated events of a product's first two years on one time axis."""
import datetime as dt
import matplotlib
matplotlib.use("Agg")
import matplotlib.dates as mdates
import matplotlib.pyplot as plt

events = [("2025-01-15", "Idea"), ("2025-03-10", "First prototype"), ("2025-06-02", "Closed beta"),
          ("2025-09-22", "Public launch"), ("2025-12-01", "10,000 users"), ("2026-03-16", "Mobile app"),
          ("2026-07-06", "Version 2"), ("2026-11-09", "100,000 users")]
dates = [dt.date.fromisoformat(d) for d, _ in events]
levels = [1, -1, 2, -2, 1, -1, 2, -2]

fig, ax = plt.subplots(figsize=(7.2, 4.2), dpi=100)
ax.axhline(0, color="#333", linewidth=1.5)
ax.vlines(dates, 0, levels, color="#8a8a8a", linewidth=1)
ax.scatter(dates, [0] * len(dates), s=40, color="#2a78d6", zorder=3)
for d, lev, (_, label) in zip(dates, levels, events):
    ax.text(d, lev + (0.12 if lev > 0 else -0.12), f"{label}\n{d:%d %b %Y}", ha="center",
            va="bottom" if lev > 0 else "top", fontsize=8.5)
ax.xaxis.set_major_locator(mdates.MonthLocator(bymonth=(1, 4, 7, 10)))
ax.xaxis.set_major_formatter(mdates.DateFormatter("%b\n%Y"))
ax.set_ylim(-3.2, 3.2)
ax.set_yticks([])
ax.spines[["top", "right", "left", "bottom"]].set_visible(False)
ax.set_title("From idea to 100,000 users in under two years", fontsize=12, fontweight="bold", loc="left")
fig.tight_layout()
fig.text(0.995, 0.008, "Source: invented sample data", ha="right", va="bottom", fontsize=7, color="#777")
fig.savefig("timeline.png"); print("wrote timeline.png")
