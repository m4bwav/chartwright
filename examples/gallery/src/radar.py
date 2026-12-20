"""Radar chart: two phones scored from 0 to 10 on six features."""
import math
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

axes_ = ["Camera", "Battery", "Screen", "Speed", "Price", "Durability"]
phones = {"Phone A": ([9, 6, 8, 9, 4, 6], "#0072B2"), "Phone B": ([6, 9, 7, 6, 8, 8], "#D55E00")}
angles = [2 * math.pi * i / len(axes_) for i in range(len(axes_))]

fig, ax = plt.subplots(figsize=(7.2, 4.2), dpi=100, subplot_kw={"projection": "polar"})
for name, (vals, colour) in phones.items():
    ax.plot(angles + angles[:1], vals + vals[:1], color=colour, linewidth=2, label=name)
    ax.fill(angles + angles[:1], vals + vals[:1], color=colour, alpha=0.15)
ax.set_theta_offset(math.pi / 2)
ax.set_theta_direction(-1)
ax.set_xticks(angles, axes_)
ax.set_ylim(0, 10)
ax.set_yticks([2, 4, 6, 8, 10], ["2", "4", "6", "8", "10"], fontsize=7, color="#777")
ax.legend(loc="upper left", bbox_to_anchor=(1.15, 1.0), frameon=False)
fig.suptitle("Phone A wins on camera and speed, Phone B on battery and price", fontsize=11, fontweight="bold", x=0.02, ha="left")
fig.tight_layout()
fig.text(0.995, 0.008, "Source: invented sample data", ha="right", va="bottom", fontsize=7, color="#777")
fig.savefig("radar.png"); print("wrote radar.png")
