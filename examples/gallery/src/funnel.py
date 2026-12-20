"""Funnel chart: visitors remaining at each of five stages of a sign-up flow."""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

stages = [("Visited", 12000), ("Viewed pricing", 5400), ("Started sign-up", 3100), ("Activated", 1450), ("Paid", 380)]
top = stages[0][1]

fig, ax = plt.subplots(figsize=(7.2, 4.2), dpi=100)
for i, (name, v) in enumerate(stages):
    ax.barh(i, v, left=-v / 2, height=0.72, color="#2a78d6", alpha=1 - 0.13 * i)          # centred bars, width = count
    kept = "" if i == 0 else f"  ({v / stages[i - 1][1]:.0%} of the stage before)"
    ax.text(top / 2 + 250, i, f"{v:,}{kept}", va="center", fontsize=9)
    ax.text(-top / 2 - 250, i, name, va="center", ha="right", fontsize=10)
ax.invert_yaxis()
ax.set_xlim(-top / 2 - 4300, top / 2 + 6300)
ax.axis("off")
ax.set_title(f"Only {stages[-1][1] / top:.1%} of visitors end up paying", fontsize=12, fontweight="bold", loc="left")
fig.tight_layout()
fig.text(0.995, 0.008, "Source: invented sample data", ha="right", va="bottom", fontsize=7, color="#777")
fig.savefig("funnel.png"); print("wrote funnel.png")
