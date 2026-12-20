"""Radial bar chart: average monthly rainfall as twelve bars around a circle."""
import math
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

months = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
rain = [86, 64, 58, 49, 52, 47, 41, 55, 68, 97, 104, 98]
width = 2 * math.pi / len(months)
angles = [i * width for i in range(len(months))]

fig, ax = plt.subplots(figsize=(7.2, 4.2), dpi=100, subplot_kw={"projection": "polar"})
ax.bar(angles, rain, width=width * 0.86, bottom=30, color=["#2a78d6" if v >= 90 else "#9cc3ee" for v in rain])
ax.set_theta_offset(math.pi / 2)
ax.set_theta_direction(-1)
ax.set_xticks(angles, months)
ax.set_yticks([30 + 50, 30 + 100], ["50 mm", "100 mm"], fontsize=7, color="#777")
ax.set_ylim(0, 140)
ax.spines["polar"].set_visible(False)
fig.suptitle("October to December are the wet months", fontsize=12, fontweight="bold", x=0.02, ha="left")
fig.tight_layout()
fig.text(0.995, 0.008, "Source: invented sample data", ha="right", va="bottom", fontsize=7, color="#777")
fig.savefig("radial-bar.png"); print("wrote radial-bar.png")
