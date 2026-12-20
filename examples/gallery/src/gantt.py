"""Gantt chart: six tasks of a small project as bars from start date to end date."""
import datetime as dt
import matplotlib
matplotlib.use("Agg")
import matplotlib.dates as mdates
import matplotlib.pyplot as plt

PHASE = {"Plan": "#0072B2", "Build": "#E69F00", "Launch": "#009E73"}
tasks = [("Research", "Plan", "2026-03-02", "2026-03-20"), ("Design", "Plan", "2026-03-16", "2026-04-10"),
         ("Prototype", "Build", "2026-04-06", "2026-05-01"), ("Build", "Build", "2026-04-27", "2026-06-12"),
         ("Testing", "Build", "2026-06-01", "2026-06-26"), ("Launch", "Launch", "2026-06-29", "2026-07-10")]

fig, ax = plt.subplots(figsize=(7.2, 4.2), dpi=100)
for i, (name, phase, start, end) in enumerate(tasks):
    s, e = dt.date.fromisoformat(start), dt.date.fromisoformat(end)
    ax.barh(i, (e - s).days, left=mdates.date2num(s), height=0.55, color=PHASE[phase])
    ax.text(mdates.date2num(e) + 1.5, i, f"{(e - s).days} days", va="center", fontsize=8, color="#555")
today = dt.date(2026, 5, 18)
ax.axvline(mdates.date2num(today), color="#e34948", linewidth=1.2)
ax.text(mdates.date2num(today) + 1.5, 5.35, "today", color="#e34948", fontsize=8)
ax.set_yticks(range(len(tasks)), [t[0] for t in tasks])
ax.invert_yaxis()
ax.xaxis_date()
ax.xaxis.set_major_locator(mdates.MonthLocator())
ax.xaxis.set_major_formatter(mdates.DateFormatter("%b %Y"))
ax.set_xlim(mdates.date2num(dt.date(2026, 2, 25)), mdates.date2num(dt.date(2026, 7, 28)))
ax.legend(handles=[plt.Rectangle((0, 0), 1, 1, color=c, label=p) for p, c in PHASE.items()], loc="lower left", frameon=False, fontsize=8)
ax.spines[["top", "right"]].set_visible(False)
ax.grid(axis="x", alpha=0.3)
ax.set_title("The build overlaps testing by two weeks", fontsize=12, fontweight="bold", loc="left")
fig.tight_layout()
fig.text(0.995, 0.008, "Source: invented sample data", ha="right", va="bottom", fontsize=7, color="#777")
fig.savefig("gantt.png"); print("wrote gantt.png")
